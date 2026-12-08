"""Local meeting notes: frontmatter, speaker names and one-place rename (no PLAUD, no network)."""
import json
import re

HEAD = re.compile(r'^### (\d\d:\d\d:\d\d) - (\d\d:\d\d:\d\d) · (.+?) <!--(S\d+)-->$', re.M)
APPLIED = re.compile(r'\n?<!-- speakers-applied: (\{.*\}) -->\s*$')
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


def applied_footer(names):
    return f'\n<!-- speakers-applied: {json.dumps(names, ensure_ascii=False, sort_keys=True)} -->\n'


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
    Returns (transcript, summary, changed)."""
    meta, body = parse_front(transcript)
    current = transcript_names(meta)
    match = APPLIED.search(body)
    applied = json.loads(match[1]) if match else {}
    renamed = {i: (applied[i], current[i]) for i in current if i in applied and applied[i] != current[i]}
    if not renamed and match and applied == {**applied, **current}:
        return transcript, summary, False

    def head(m):
        old_new = renamed.get(m[4])
        if old_new and m[3] == old_new[0]:
            return f'### {m[1]} - {m[2]} · {old_new[1]} <!--{m[4]}-->'
        return m[0]
    body = APPLIED.sub('', body).rstrip('\n') + '\n'
    body = HEAD.sub(head, body) + applied_footer({**applied, **current})
    new_summary = summary
    if summary is not None and renamed:
        mapping = {old: new for old, new in renamed.values() if old != new}
        if mapping:
            pattern = re.compile('(?:' + '|'.join(re.escape(o) for o in sorted(mapping, key=len, reverse=True)) + ')(?![0-9])')
            smeta, sbody = parse_front(summary)
            new_summary = dump_front(smeta, pattern.sub(lambda m: mapping[m[0]], sbody)) if smeta else pattern.sub(lambda m: mapping[m[0]], summary)
    return dump_front(meta, body), new_summary, True


def set_name(transcript, speaker_id, name):
    """Edit one `speaker_Sn` property (what the user does in Obsidian's Properties panel)."""
    meta, body = parse_front(transcript)
    if f'speaker_{speaker_id}' not in meta:
        raise RuntimeError('SPEAKER_ID_UNKNOWN')
    meta[f'speaker_{speaker_id}'] = name
    return dump_front(meta, body)
