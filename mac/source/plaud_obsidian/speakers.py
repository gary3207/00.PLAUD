"""Local meeting notes: frontmatter, speaker names and one-place rename (no PLAUD, no network)."""
import json
import re

# Turn headings carry no marker; the speaker id of each turn is kept in one footer comment (`speaker-turns`).
# The legacy form `... · 화자1 <!--S1-->` is still read and converted.
HEAD = re.compile(r'^### (\d\d:\d\d:\d\d) - (\d\d:\d\d:\d\d) · (.+?)(?: <!--(S\d+)-->)?( \[\[[^\]\n]+\|▶\]\])?$', re.M)
APPLIED = re.compile(r'\n?<!-- speakers-applied: (\{.*?\}) -->[ \t]*')
TURNS = re.compile(r'\n?<!-- speaker-turns: ([S\d ]*) -->[ \t]*')
WARNING = re.compile(r'^> \[!warning\] 일부 구간 누락 가능: .*$', re.M)
WARNING_TEXT = '> [!warning] 일부 구간 누락 가능: 잡음·반복 구간에서 인식이 중단돼 그 구간의 단어가 빠졌을 수 있습니다. 원본 오디오로 확인하세요.'
SPEAKER_KEY = re.compile(r'speaker_(S\d+)')


def parse_front(text):
    """Tolerant frontmatter: Obsidian rewrites quoted JSON scalars as plain YAML, so accept both.
    shortcut: flat `key: scalar` lines only; nested YAML is ignored (and dropped on rewrite)."""
    if not text.startswith('---\n'):
        return {}, text
    end = text.find('\n---\n', 4)
    if end < 0:
        return {}, text
    meta = {}
    for line in text[4:end].splitlines():
        key, sep, value = line.partition(':')
        if not sep or not key.strip():
            continue
        value = value.strip()
        try:
            meta[key.strip()] = json.loads(value)
        except ValueError:
            quoted = len(value) > 1 and value[0] == value[-1] and value[0] in '\'"'
            meta[key.strip()] = value[1:-1] if quoted else value
    return meta, text[end + 5:].lstrip('\n')


def dump_front(meta, body):
    head = '\n'.join(f'{k}: {json.dumps(v, ensure_ascii=False)}' for k, v in meta.items())
    return f'---\n{head}\n---\n\n{body}'


def footer(names, turn_ids):
    return (f'\n<!-- speakers-applied: {json.dumps(names, ensure_ascii=False, sort_keys=True)} -->\n'
            f'<!-- speaker-turns: {" ".join(turn_ids)} -->\n')


def transcript_names(meta):
    names = {}
    for key, value in meta.items():
        match = SPEAKER_KEY.fullmatch(key)
        if match and value not in (None, ''):
            names[match[1]] = str(value)
    return names


def sync_names(transcript, summary=None):
    """Apply the `speaker_Sn` frontmatter names. A turn whose visible name still equals the name applied
    last time follows the new name; a turn the user edited by hand keeps its own name.
    Also converts the legacy per-heading `<!--Sn-->` markers. Returns (transcript, summary, changed)."""
    meta, body = parse_front(transcript)
    current = transcript_names(meta)
    match = APPLIED.search(body)
    applied = json.loads(match[1]) if match else {}
    heads = list(HEAD.finditer(body))
    turn_match = TURNS.search(body)
    ids = turn_match[1].split() if turn_match else []
    legacy = any(m[4] for m in heads)
    if legacy:
        ids = [m[4] for m in heads]
    if len(ids) != len(heads):  # the user added or removed a heading: fall back to the unique applied name -> id
        by_name = {}
        for i, n in applied.items():
            by_name.setdefault(n, []).append(i)
        ids = [(by_name.get(m[3]) or [None])[0] if len(by_name.get(m[3], [])) == 1 else None for m in heads]
    renamed = {i: (applied[i], current[i]) for i in current if i in applied and applied[i] != current[i]}
    old_warning = bool(WARNING.search(body) and WARNING_TEXT not in body)
    if not renamed and match and turn_match and not legacy and not old_warning and applied == {**applied, **current}:
        return transcript, summary, False
    pieces, last = [], 0
    for m, sid in zip(heads, ids):
        old_new = renamed.get(sid)
        name = old_new[1] if old_new and m[3] == old_new[0] else m[3]
        pieces.append(body[last:m.start()] + f'### {m[1]} - {m[2]} · {name}{m[5] or ""}')
        last = m.end()
    body = ''.join(pieces) + body[last:]
    body = WARNING.sub(WARNING_TEXT, TURNS.sub('', APPLIED.sub('', body))).rstrip('\n') + '\n'
    body += footer({**applied, **current}, [i or 'S0' for i in ids])
    new_summary = summary
    if summary is not None and renamed:
        mapping = {old: new for old, new in renamed.values() if old != new}
        if mapping:
            pattern = re.compile('(?:' + '|'.join(re.escape(o) for o in sorted(mapping, key=len, reverse=True)) + ')(?![0-9])')
            smeta, sbody = parse_front(summary)
            new_summary = dump_front(smeta, pattern.sub(lambda m: mapping[m[0]], sbody)) if smeta else pattern.sub(lambda m: mapping[m[0]], summary)
    return dump_front(meta, body), new_summary, True


def seconds(clock):
    h, m, s = map(int, clock.split(':'))
    return h * 3600 + m * 60 + s


def add_play_links(body, audio_name):
    """Append a `▶` link to every turn heading; Media Extended plays only `#t=start,end`. Idempotent.
    shortcut: headings hold whole seconds, so a link can include up to ~1 s of the neighbouring turn;
    store 0.1 s times in the note if that proves too coarse."""
    def head(m):
        start, end = seconds(m[1]), max(seconds(m[2]), seconds(m[1])) + 1
        legacy = f' <!--{m[4]}-->' if m[4] else ''
        return f'### {m[1]} - {m[2]} · {m[3]}{legacy} [[{audio_name}#t={start},{end}|▶]]'
    return HEAD.sub(head, body)


TRANSLATION = re.compile(r'\n\n> \*\*\[한글 번역\]\*\*[^\n]*')
TURN_TEXT = re.compile(r'^(### [^\n]*\n\n)([^\n]+)$(?!\n\n> \*\*\[한글 번역\])', re.M)


def is_english(text):
    ascii_letters = len(re.findall(r'[A-Za-z]', text))
    return ascii_letters >= 12 and ascii_letters * 2 >= len(re.findall(r'[A-Za-z가-힣]', text))


def add_translations(body, translate):
    """Insert a Korean line below each English turn text. translate(text) -> Korean. Idempotent."""
    out, last = [], 0
    for m in TURN_TEXT.finditer(body):
        if not is_english(m[2]):
            continue
        out.append(body[last:m.end()])
        out.append(f'\n\n> **[한글 번역]** {translate(m[2].strip()).replace(chr(10), " ")}')
        last = m.end()
    out.append(body[last:])
    return ''.join(out)


TIME = re.compile(r'(?<![\d:\[])(\d{1,2}:\d{2}(?::\d{2})?)(?![\d:\]])(?! ?\[\[)')


def link_checks(body, audio_name, span=10):
    """Add a `▶` link after each timestamp in the `## 확인 필요` section: plays `span` seconds from that point.
    Only that section is touched. Idempotent (timestamps already followed by a link are skipped)."""
    head = body.find('## 확인 필요')
    if head < 0:
        return body
    def stamp(m):
        parts = [int(x) for x in m[1].split(':')]
        start = parts[0] * 3600 + parts[1] * 60 + parts[2] if len(parts) == 3 else parts[0] * 60 + parts[1]
        return f'{m[1]} [[{audio_name}#t={start},{start + span}|▶]]'
    return body[:head] + TIME.sub(stamp, body[head:])


def set_name(transcript, speaker_id, name):
    """Edit one `speaker_Sn` property (what the user does in Obsidian's Properties panel)."""
    meta, body = parse_front(transcript)
    if f'speaker_{speaker_id}' not in meta:
        raise RuntimeError('SPEAKER_ID_UNKNOWN')
    meta[f'speaker_{speaker_id}'] = name
    return dump_front(meta, body)
