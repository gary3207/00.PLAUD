"""Choose which PLAUD "My files" folders to import (subfolders included).

The official MCP list has no folder information, so folders are read through the workspace API
(`/file-app/v4/folders/content`) and matched to MCP recordings by the 32-hex recording ID.
"""
import re

MAX_NODES = 5000
MAX_DEPTH = 10
MAX_PAGES = 100
_CORE = re.compile(r'[0-9a-f]{32}')
RECORDING_NODE = re.compile(r'on_w_[0-9a-f]{32}')


def core_id(value):
    """The 32-hex part shared by `of_…`/`f_…` recording IDs; None when absent."""
    match = _CORE.search(value) if isinstance(value, str) else None
    return match.group(0) if match else None


def normalize(value):
    """List (or comma-separated string) of folder paths -> trimmed, unique, non-empty strings."""
    if value is None or value == '':
        return []
    if isinstance(value, str):
        value = value.split(',')
    if not isinstance(value, (list, tuple)) or not all(isinstance(item, str) for item in value):
        raise ValueError('FOLDERS_SETTING_INVALID')
    result = []
    for item in value:
        item = '/'.join(part.strip() for part in item.split('/') if part.strip())
        if item and item.casefold() not in [seen.casefold() for seen in result]:
            result.append(item)
    return result


def key(path):
    return '/'.join(part.strip().casefold() for part in path.split('/') if part.strip())


def _items(api, node_id):
    """Every entry of one folder, following next_cursor; fails closed on a repeating cursor."""
    items, cursor, cursors = [], None, set()
    for _ in range(MAX_PAGES):
        data = api.folder_content(node_id, cursor)
        page = data.get('items')
        if not isinstance(page, list) or not all(isinstance(item, dict) for item in page):
            raise ValueError('FOLDER_SCHEMA')
        items.extend(page)
        cursor = data.get('next_cursor')
        if not cursor:
            if len({item.get('node_id') for item in items}) != len(items):
                raise ValueError('FOLDER_PAGINATION')
            return items
        if not page or not isinstance(cursor, str) or cursor in cursors:
            raise ValueError('FOLDER_PAGINATION')
        cursors.add(cursor)
    raise ValueError('FOLDER_PAGINATION')


def scan(api, selected=None):
    """Walk My files. Returns (folders, ids, found).

    folders: [{'path', 'recordings', 'subfolders'}] for each real folder visited, parents first.
    ids: {recording core ID: selected folder path} for recordings inside the selected folders and their
    descendants; the deepest selected folder wins.
    found: normalized keys of selected folders that exist.
    selected=None walks everything (listing); otherwise only branches that lead to a selection.

    A recording appears in a folder listing as a container node (type 1): `on_w_<32hex>` ids carry the
    recording ID themselves (no request needed); any other container holds only file entries (type 2), and
    every file entry counts, so folder totals can include files the MCP inventory does not list.
    """
    wanted = {key(path) for path in selected or ()}
    folders, ids, found, visited = [], {}, set(), [0]

    def visit(node_id, path, inside, depth):
        """Returns recording IDs when the node is a recording container, None when it is a folder."""
        visited[0] += 1
        if depth > MAX_DEPTH or visited[0] > MAX_NODES:
            raise ValueError('FOLDER_TREE_TOO_LARGE')
        entries = _items(api, node_id)
        files = [core_id(item.get('file_id')) for item in entries if item.get('type') == 2]
        files = [file for file in files if file]
        if entries and all(item.get('type') == 2 for item in entries):
            if inside:
                ids.update(dict.fromkeys(files, inside))
            return files
        summary = {'path': '/'.join(path), 'recordings': 0, 'subfolders': 0}
        if path:
            folders.append(summary)
        direct = set(files)
        for item in entries:
            if item.get('type') != 1:
                continue
            name, child_id = item.get('name'), item.get('node_id')
            if not isinstance(name, str) or not name or not isinstance(child_id, str):
                raise ValueError('FOLDER_SCHEMA')
            if RECORDING_NODE.fullmatch(child_id):
                direct.add(child_id[-32:])
                continue
            child = path + [name]
            child_key = key('/'.join(child))
            hit = '/'.join(child) if child_key in wanted else inside
            if child_key in wanted:
                found.add(child_key)
            if selected is None or hit or any(w.startswith(child_key + '/') for w in wanted):
                nested = visit(child_id, child, hit, depth + 1)
                if nested is None:
                    summary['subfolders'] += 1
                else:
                    direct.update(nested)
        summary['recordings'] = len(direct)
        if inside:
            ids.update(dict.fromkeys(direct, inside))
        return None

    visit('root', [], '', 0)
    return folders, ids, found


def recording_folders(api, selected):
    """{core ID: selected folder path} for every recording in the selected folders; unknown -> FOLDER_NOT_FOUND."""
    _, ids, found = scan(api, selected)
    if any(key(path) not in found for path in selected):
        raise ValueError('FOLDER_NOT_FOUND')
    return ids


def recording_ids(api, selected):
    return set(recording_folders(api, selected))
