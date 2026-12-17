"""Incremental local pipeline: PLAUD audio (API) -> local STT + diarization -> notes + local summary."""
import json
import os
import re
import shutil
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from . import local_stt, speakers
from .engine import atomic_write, digest, paths, readable_target, writer_lock, record_id
from .mcp_transport import MCPToolError

PIPELINE = 'local-v1'
MAX_AUDIO = 2 * 1024 ** 3
CHUNK_CHARS = 30000  # one LLM call up to ~40k chars; longer transcripts are summarized in chunks then merged
ROOT = Path.home() / 'Hermes/Projects/00.Agent/00.Hermes/source/local-ai'  # shortcut: default install location on this Mac
DEFAULTS = {
    'output': 'Meeting Minutes',
    'transcribe_cli': str(ROOT / 'bin/transcribe.cpp/build/bin/transcribe-cli'),
    'stt_model': str(ROOT / 'models/cohere-transcribe-2.0/cohere-transcribe-2.0-Q8_0.gguf'),
    'diar_model': str(ROOT / 'models/Nemotron-3-Diarization/Nemotron-3-Diarization-Q8_0.gguf'),
    'ffmpeg': shutil.which('ffmpeg') or next(iter(sorted(Path.home().glob('.hermes/tools/ffmpeg-*/ffmpeg'))), ''),
    'llm_url': 'http://127.0.0.1:8081/v1/chat/completions',
    'stt_style': 'verbatim',
}

SYSTEM = ('당신은 회의록 작성자입니다. 입력은 자동 음성인식(STT)과 자동 화자 분리 결과라서 고유명사, 약어, 숫자, 단위에 오인식이 있습니다. '
          '전사에 없는 내용은 쓰지 말고, 오인식을 추측해서 고치거나 의미를 덧붙이지 마세요(제품명·약어·인명을 해석하지 말고 전사 표기 그대로 쓰세요). '
          '화자는 전사에 표기된 이름 그대로 쓰세요.')
PROMPT = '''아래 전사를 바탕으로 한국어 마크다운 회의록 요약을 작성하세요. 제목(# )은 쓰지 말고 다음 섹션만 이 순서로 쓰세요.

## 한 줄 요약
## 하이라이트
(핵심 사항 5~10개 번호 목록. 각 항목 끝에 근거 시각을 괄호로 쓰되, 전사 줄 앞의 [00:12:21] 같은 값을 그대로 인용하세요. 예: (00:12:21))
## 안건별 요약
(안건마다 ### 소제목과 불릿. 수치·일정·결정사항을 구체적으로)
## 할 일
(표: 내용 | 담당 | 기한 | 근거 시각. 전사에 근거가 있는 것만. 없으면 "없음")
## 확인 필요
(오인식이 의심되는 수치·고유명사·약어 중 중요한 것만 최대 10개. 전사 표기와 시각만 적고 추정 설명은 쓰지 마세요. 본문에서도 의심 표기에는 [확인 필요]만 붙이세요)

전사:
'''


def local_settings(settings):
    local = {**DEFAULTS, **(settings.get('local') or {})}
    dests = local.get('destinations')
    if not isinstance(dests, dict) or not dests:
        raise RuntimeError('LOCAL_DESTINATIONS_REQUIRED')
    return local, {str(k): Path(v) for k, v in dests.items()}


def clock(seconds):
    s = int(seconds)
    return f'{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}'


def render_transcript(record, turns, source_hash, warnings=()):
    ids = list(dict.fromkeys(t['speaker'] for t in turns))
    names = {i: f'화자{n}' for n, i in enumerate(ids, 1)}
    meta = {'plaud_plugin': 'hermes-plaud', 'plaud_record_id': record['id'], 'plaud_artifact_key': 'Transcript',
            'plaud_kind': 'Transcript', 'plaud_pipeline': PIPELINE, 'plaud_source_sha256': source_hash,
            'title': record.get('title', ''), 'recorded_at': record.get('start_at') or record.get('created_at', '')}
    meta.update({f'speaker_{i}': n for i, n in names.items()})
    title = (record.get('title') or record['id']).replace('\n', ' ')
    blocks = [f'# {title} — Transcript\n\n**녹음 시각:** {meta["recorded_at"] or "알 수 없음"}\n\n'
              '> 자동 전사(Cohere Transcribe 2)와 자동 화자 분리(Nemotron-3-Diarization) 결과이며 교정하지 않았습니다. '
              '위 속성의 `speaker_S1` 같은 값을 고치면 화자 이름이 전체에 적용되고, 줄의 이름만 고치면 그 줄만 바뀝니다. '
              '같은 사람이 여러 화자로 나뉘었다면 그 화자들에 같은 이름을 넣으세요. 반영은 `hermes plaud speakers` 또는 다음 `local-sync` 때 이루어집니다.']
    if warnings:
        blocks.append(speakers.WARNING_TEXT)
    for t in turns:
        blocks.append(f'### {clock(t["start"])} - {clock(t["end"])} · {names[t["speaker"]]}\n\n{t["text"]}')
    if not turns:
        blocks.append('인식된 음성이 없습니다.')
    return speakers.dump_front(meta, '\n\n'.join(blocks) + '\n' + speakers.footer(names, [t['speaker'] for t in turns]))


def transcript_for_llm(note):
    _, body = speakers.parse_front(note)
    lines = []
    for m in re.finditer(r'^### (\d\d:\d\d:\d\d) - \d\d:\d\d:\d\d · (.+?)(?: <!--S\d+-->)?(?: \[\[[^\]\n]+\|▶\]\])?\n\n(.*?)(?=\n\n### |\n<!-- speakers-applied|\Z)', body, re.M | re.S):
        lines.append(f'[{m[1]}] {m[2]}: {speakers.TRANSLATION.sub("", m[3]).strip()}')
    return '\n'.join(lines)


TRANSLATE_SYSTEM = ('다음은 한국어 회의 녹음 전사문 중 영어 발화입니다. 자연스러운 한국어로 번역하세요. '
                    '고유명사·제품명·약어(예: DRCC, OCI, Exadata)는 원문 그대로 쓰고, 번역문만 출력하세요.')


def translate_transcript(path, url):
    """Insert a Korean line below each English turn of a Transcript note. Idempotent."""
    meta, body = speakers.parse_front(path.read_text(encoding='utf-8'))
    new_body = speakers.add_translations(body, lambda text: chat(url, TRANSLATE_SYSTEM, text))
    if new_body != body:
        atomic_write(path, speakers.dump_front(meta, new_body).encode('utf-8'))


def served_model(url):
    """First model id the server lists: Splash rejects unknown names such as 'local' (llama-server ignored them)."""
    try:
        with urllib.request.urlopen(url.rsplit('/chat/completions', 1)[0] + '/models', timeout=10) as response:
            return json.load(response)['data'][0]['id']
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        raise RuntimeError('LOCAL_LLM_UNAVAILABLE') from None


def chat(url, system, user, max_tokens=24000):
    body = json.dumps({'model': served_model(url), 'temperature': 0.2, 'max_tokens': max_tokens,
                       'chat_template_kwargs': {'enable_thinking': False},
                       'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}).encode()
    request = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(request, timeout=3600) as response:
            text = json.load(response)['choices'][0]['message']['content']
    except urllib.error.HTTPError as exc:  # the server answered: report its reason instead of "unavailable"
        raise RuntimeError(f'LOCAL_LLM_HTTP_{exc.code}: {exc.read(300).decode("utf-8", "replace")}') from None
    except (OSError, ValueError, KeyError, IndexError):
        raise RuntimeError('LOCAL_LLM_UNAVAILABLE') from None
    text = re.sub(r'<think>.*?</think>', '', text or '', flags=re.S).strip()
    if not text:
        raise RuntimeError('LOCAL_LLM_EMPTY')
    return text


def summarize(url, transcript):
    if len(transcript) <= CHUNK_CHARS * 4 // 3:
        return chat(url, SYSTEM, PROMPT + transcript)
    chunks, current = [], ''
    for line in transcript.splitlines():
        if current and len(current) + len(line) > CHUNK_CHARS:
            chunks.append(current)
            current = ''
        current += line + '\n'
    chunks.append(current)
    parts = [chat(url, SYSTEM, PROMPT + c) for c in chunks]
    merged = '\n\n'.join(f'### 부분 {n}\n{p}' for n, p in enumerate(parts, 1))
    return chat(url, SYSTEM, '다음은 긴 회의를 나눠 요약한 부분 요약들입니다. 중복을 합치고 같은 섹션 형식으로 하나의 요약으로 통합하세요. '
                '시각과 [확인 필요] 표시는 유지하세요.\n\n' + merged)


def render_summary(record, body, source_hash):
    meta = {'plaud_plugin': 'hermes-plaud', 'plaud_record_id': record['id'], 'plaud_artifact_key': 'Summary',
            'plaud_kind': 'Summary', 'plaud_pipeline': PIPELINE, 'plaud_source_sha256': source_hash,
            'title': record.get('title', ''), 'recorded_at': record.get('start_at') or record.get('created_at', '')}
    title = (record.get('title') or record['id']).replace('\n', ' ')
    return speakers.dump_front(meta, f'# {title} — Summary\n\n**녹음 시각:** {meta["recorded_at"] or "알 수 없음"}\n\n'
                                     '> 로컬 모델이 자동 전사본만으로 작성한 요약입니다. [확인 필요] 항목은 원본 확인이 필요합니다.\n\n' + body.strip() + '\n')


def index_notes(output):
    index = {}
    for path in output.rglob('*.md'):
        if path.is_symlink():
            continue
        try:
            head = path.read_text(encoding='utf-8')[:4000]
        except (OSError, UnicodeError):
            continue
        meta, _ = speakers.parse_front(head)
        if meta.get('plaud_plugin') == 'hermes-plaud' and isinstance(meta.get('plaud_record_id'), str):
            index.setdefault((meta['plaud_record_id'], meta.get('plaud_artifact_key')), []).append((path, meta))
    return index


def download(url, target):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != 'https' or not parsed.netloc:
        raise RuntimeError('PLAUD_AUDIO_URL_INVALID')
    size = 0
    try:
        with urllib.request.urlopen(url, timeout=120) as response, open(target, 'wb') as out:
            while chunk := response.read(1 << 20):
                size += len(chunk)
                if size > MAX_AUDIO:
                    raise RuntimeError('PLAUD_AUDIO_TOO_LARGE')
                out.write(chunk)
    except OSError:
        raise RuntimeError('PLAUD_AUDIO_DOWNLOAD_FAILED') from None
    if not size:
        raise RuntimeError('PLAUD_AUDIO_DOWNLOAD_FAILED')


def route(record, dests):
    """PLAUD folder path -> (destination vault, sub-path inside it). Unmapped folders are skipped."""
    parts = [p for p in (record.get('folder') or '').split('/') if p]
    if not parts:
        return None, None
    for name, path in dests.items():
        if name.casefold() == parts[0].casefold():
            return path, '/'.join(parts[1:])
    return None, None


def default_stt(local, source, record, work):
    file = source.transport.call('get_file', {'file_id': record['id']})
    mp3, wav = Path(work) / 'audio.mp3', Path(work) / 'audio.wav'
    download(file.get('presigned_url'), mp3)
    local_stt.to_wav(local['ffmpeg'], mp3, wav)
    words, warnings = local_stt.transcribe(local['transcribe_cli'], local['stt_model'], wav, style=local['stt_style'])
    return local_stt.build_turns(words, local_stt.diarize(local['transcribe_cli'], local['diar_model'], wav)), warnings


def sync_all_names(outputs):
    """Apply speaker-name edits in every local Transcript note (and its Summary)."""
    changed = 0
    for output in outputs:
        index = index_notes(output)
        for (rid, key), items in index.items():
            if key != 'Transcript' or len(items) != 1 or items[0][1].get('plaud_pipeline') != PIPELINE:
                continue
            path = items[0][0]
            summaries = index.get((rid, 'Summary'), [])
            summary_path = summaries[0][0] if len(summaries) == 1 else None
            transcript = path.read_text(encoding='utf-8')
            summary = summary_path.read_text(encoding='utf-8') if summary_path else None
            new_t, new_s, did = speakers.sync_names(transcript, summary)
            if did:
                atomic_write(path, new_t.encode('utf-8'))
                if summary_path and new_s != summary:
                    atomic_write(summary_path, new_s.encode('utf-8'))
                changed += 1
    return changed


def link_summary(items, audio_name):
    """Idempotent: links the timestamps of the single Summary note of a recording, if it exists."""
    if len(items) != 1:
        return 0
    path = items[0][0]
    text = path.read_text(encoding='utf-8')
    fmeta, body = speakers.parse_front(text)
    linked = speakers.link_checks(body, audio_name)
    if linked != body:
        atomic_write(path, speakers.dump_front(fmeta, linked).encode('utf-8'))
        return 1
    return 0


def attach_audio(settings, source, only=None):
    """Save a compressed copy of each recording in the vault and add a `▶` link to every turn of its Transcript.
    Idempotent: a note that already has `plaud_audio` and its file is skipped. `only`: record ids to handle."""
    local, dests = local_settings(settings)
    report = {'attached': 0, 'skipped': 0, 'failed': [], 'audio_bytes': 0, 'speaker_notes_updated': 0}
    outputs = []
    for vault in dests.values():
        output, state = paths(dict(settings, vault=str(vault), output=local['output']))
        outputs.append((vault.resolve(), output))
    with writer_lock(state):
        work_root = state / 'tmp'
        work_root.mkdir(parents=True, exist_ok=True)
        report['speaker_notes_updated'] = sync_all_names([output for _, output in outputs])
        for vault, output in outputs:
            index = index_notes(output)
            for (rid, key), items in sorted(index.items(), key=lambda kv: kv[0][0]):
                if key != 'Transcript' or len(items) != 1 or (only and rid not in only):
                    continue
                note, meta = items[0]
                audio = vault / meta['plaud_audio'] if meta.get('plaud_audio') else None
                if audio and audio.is_file() and audio.stat().st_size:
                    report['skipped'] += 1
                    link_summary(index.get((rid, 'Summary'), []), audio.name)
                    continue
                try:
                    audio = output / '_audio' / note.parent.relative_to(output) / f'{rid}.mp3'
                    with tempfile.TemporaryDirectory(dir=work_root) as work:
                        file = source.transport.call('get_file', {'file_id': rid})
                        original = Path(work) / 'audio.mp3'
                        download(file.get('presigned_url'), original)
                        audio.parent.mkdir(parents=True, exist_ok=True)
                        part = audio.with_suffix('.part.mp3')
                        local_stt.to_mp3(local['ffmpeg'], original, part)
                        os.replace(part, audio)
                    text = note.read_text(encoding='utf-8')
                    fmeta, body = speakers.parse_front(text)
                    fmeta['plaud_audio'] = audio.relative_to(vault).as_posix()
                    atomic_write(note, speakers.dump_front(fmeta, speakers.add_play_links(body, audio.name)).encode('utf-8'))
                    link_summary(index.get((rid, 'Summary'), []), audio.name)
                    report['attached'] += 1
                    report['audio_bytes'] += audio.stat().st_size
                except RuntimeError as exc:
                    if isinstance(exc, MCPToolError) and exc.diagnostic.get('code') == 'PLAUD_AUTH_REQUIRED':
                        raise
                    code = str(exc)
                    report['failed'].append({'id': rid, 'error': code if re.fullmatch(r'[A-Z][A-Z0-9_]{2,100}', code) else 'RuntimeError'})
    return report


def local_sync(settings, source, *, limit=None, stt=None, summarizer=None):
    local, dests = local_settings(settings)
    stt = stt or (lambda record, work: default_stt(local, source, record, work))
    summarizer = summarizer or (lambda text: summarize(local['llm_url'], text))
    outputs = {}
    for name, vault in dests.items():
        output, state = paths(dict(settings, vault=str(vault), output=local['output']))
        output.mkdir(parents=True, exist_ok=True)
        outputs[name] = output
    report = {'processed': 0, 'skipped': 0, 'summary_pending': [], 'failed': [], 'unmapped': 0, 'speaker_notes_updated': 0,
              'translation_pending': []}

    def translate(path, rid):  # a translation failure must not block the summary; the next run retries it
        try:
            translate_transcript(path, local['llm_url'])
        except RuntimeError:
            report['translation_pending'].append(rid)
    with writer_lock(state):
        report['speaker_notes_updated'] = sync_all_names(outputs.values())
        indexes = {output: index_notes(output) for output in outputs.values()}
        work_root = state / 'tmp'
        work_root.mkdir(parents=True, exist_ok=True)
        for record in source.list_records():
            vault, sub = route(record, dests)
            if vault is None:
                report['unmapped'] += 1
                continue
            output = outputs[next(k for k, v in dests.items() if v == vault)]
            index = indexes[output]
            rid = record_id(record['id'])
            source_hash = digest([PIPELINE, rid])  # shortcut: list rows carry no duration, so edited audio is not detected; delete the notes to redo
            t_items, s_items = index.get((rid, 'Transcript'), []), index.get((rid, 'Summary'), [])
            if len(t_items) > 1 or len(s_items) > 1:
                report['failed'].append({'id': rid, 'error': 'MULTIPLE_EXISTING_TARGETS'})
                continue
            fresh = bool(t_items) and t_items[0][1].get('plaud_source_sha256') == source_hash
            if fresh and s_items and s_items[0][1].get('plaud_source_sha256') == source_hash:
                report['skipped'] += 1
                translate(t_items[0][0], rid)
                continue
            if limit is not None and report['processed'] >= limit:
                break
            target = dict(record, folder=sub)
            try:
                if fresh:
                    t_path = t_items[0][0]
                else:
                    with tempfile.TemporaryDirectory(dir=work_root) as work:
                        turns, warnings = stt(record, work)
                    t_path = t_items[0][0] if t_items else readable_target(output, target, 'Transcript')
                    atomic_write(t_path, render_transcript(record, turns, source_hash, warnings).encode('utf-8'))
                translate(t_path, rid)
                transcript = transcript_for_llm(t_path.read_text(encoding='utf-8'))
                if transcript:
                    try:
                        body = summarizer(transcript)
                    except RuntimeError as exc:  # transcript is kept; summary is retried on the next run
                        report['summary_pending'].append({'id': rid, 'error': str(exc)})
                        report['processed'] += 1
                        continue
                    s_path = s_items[0][0] if s_items else readable_target(output, target, 'Summary', reserved=(t_path,))
                    atomic_write(s_path, render_summary(record, body, source_hash).encode('utf-8'))
                report['processed'] += 1
            except RuntimeError as exc:
                code = str(exc)
                if isinstance(exc, MCPToolError) and exc.diagnostic.get('code') == 'PLAUD_AUTH_REQUIRED':
                    raise  # the user must log in again; every following record would fail the same way
                report['failed'].append({'id': rid, 'error': code if re.fullmatch(r'[A-Z][A-Z0-9_]{2,100}', code) else 'RuntimeError'})
    return report
