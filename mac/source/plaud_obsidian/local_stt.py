"""Local STT (Cohere Transcribe 2) and diarization (Nemotron-3-Diarization) through transcribe.cpp."""
import re
import subprocess
from pathlib import Path

LMC = Path.home() / 'Hermes/Projects/00.Agent/00.Local_Model_Control/source/lmc.py'
STT_CLIENT = LMC.parent / 'scripts/stt_client.py'  # resident STT server, else a one-shot CLI under lmc (exit 75 = refused)

WORD = re.compile(r'^\s+\[\s*([\d.]+)\s*->\s*([\d.]+)\]\s(.+)$')
SEGMENT = re.compile(r'^\s+\[\s*([\d.]+)\s*->\s*([\d.]+)\]\s+(S\d+)\s*$')
GAP = 3.0  # same speaker pauses longer than this start a new turn
MIN_SPEAKER = 5.0  # seconds; diarizers emit spurious speakers with a few seconds of speech


def run(cmd, timeout=3600, partial_ok=False, profile=None, guarded=False):
    """stdout of the CLI; partial output is accepted from the model, not from a guard refusal."""
    if profile:
        cmd = ['/usr/bin/python3', '-I', LMC, 'run', profile, '--', *cmd]
    try:
        result = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding='utf-8',
                                timeout=timeout, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        raise RuntimeError('LOCAL_STT_UNAVAILABLE') from None
    if (profile or guarded) and result.returncode == 75:
        raise RuntimeError('LOCAL_STT_GUARD_REFUSED')
    if result.returncode and not partial_ok:
        raise RuntimeError('LOCAL_STT_FAILED')
    return result.stdout


def to_wav(ffmpeg, source, target):
    run([ffmpeg, '-y', '-loglevel', 'error', '-i', source, '-ar', 16000, '-ac', 1, '-c:a', 'pcm_s16le', target])


def to_mp3(ffmpeg, source, target, kbps=32):
    """Speech-quality mono mp3 for listening inside the vault (about 0.24 MB per minute)."""
    run([ffmpeg, '-y', '-loglevel', 'error', '-i', source, '-ac', 1, '-ar', 16000, '-b:a', f'{kbps}k', target])


def parse_words(text):
    words, on = [], False
    for line in text.splitlines():
        if line.startswith('words:'):
            on = True
        elif on:
            match = WORD.match(line)
            if match:
                words.append({'start': float(match[1]), 'end': float(match[2]), 'text': match[3].strip()})
    return words


def parse_segments(text):
    segments, on = [], False
    for line in text.splitlines():
        if line.startswith('speaker segments:'):
            on = True
        elif on:
            match = SEGMENT.match(line)
            if match:
                segments.append({'start': float(match[1]), 'end': float(match[2]), 'speaker': match[3]})
    return segments


def transcribe(cli, model, wav, language='ko', style='verbatim'):
    """-> (words, warnings). The model loops on some noisy 35 s chunks and exits nonzero with 'output truncated'
    or 'word alignment ... failed' while still printing every other word: keep those words and report the gap."""
    out = run(['/usr/bin/python3', '-I', STT_CLIENT, '--cli', cli, '-m', model, '-l', language, '--style', style, wav],
              partial_ok=True, guarded=True)
    words = parse_words(out)
    if not words and 'words: 0' not in out:
        raise RuntimeError('LOCAL_STT_FAILED')
    warnings = [line.split(':', 1)[1].strip() for line in out.splitlines() if line.startswith('run:') and 'ok' not in line]
    return words, warnings


def diarize(cli, model, wav):
    return parse_segments(run([cli, '-q', '-m', model, wav], profile='nemotron-diar'))


def drop_minor(segments):
    totals = {}
    for s in segments:
        totals[s['speaker']] = totals.get(s['speaker'], 0) + s['end'] - s['start']
    keep = {k for k, v in totals.items() if v >= max(MIN_SPEAKER, 0.01 * sum(totals.values()))}
    return [s for s in segments if s['speaker'] in keep]


def speaker_at(word, segments):
    best, overlap = None, 0.0
    for s in segments:
        ov = min(word['end'], s['end']) - max(word['start'], s['start'])
        if ov > overlap:
            best, overlap = s['speaker'], ov
    if best:
        return best
    mid = (word['start'] + word['end']) / 2
    return min(segments, key=lambda s: 0 if s['start'] <= mid <= s['end'] else min(abs(s['start'] - mid), abs(s['end'] - mid)))['speaker']


def build_turns(words, segments):
    """Word-level merge: each word takes the speaker it overlaps most; speaker ids become S1.. by first appearance."""
    segments = drop_minor(segments)
    if not words:
        return []
    ids, turns = {}, []
    for word in words:
        raw = speaker_at(word, segments) if segments else 'S1'
        sid = ids.setdefault(raw, f'S{len(ids) + 1}')
        last = turns[-1] if turns else None
        if last and last['speaker'] == sid and word['start'] - last['end'] < GAP:
            last['text'] += ' ' + word['text']
            last['end'] = word['end']
        else:
            turns.append({'speaker': sid, 'start': word['start'], 'end': word['end'], 'text': word['text']})
    return turns
