"""Folder selection: synthetic My files trees only; no account, network or Keychain."""
import importlib.util
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from plaud_obsidian import folders, provider


def hexid(n):
    return '%032x' % n


def folder(name, node):
    return {'type': 1, 'name': name, 'node_id': node, 'file_id': '', 'child_count': 1}


def container(n, title='Recording'):
    """A recording as My files lists it: a type-1 node whose id carries the recording id."""
    return {'type': 1, 'name': '%s %d' % (title, n), 'node_id': 'on_w_' + hexid(n), 'file_id': '', 'child_count': 1}


def rec(n, prefix='of_'):
    return {'type': 2, 'name': 'file', 'node_id': 'n_rec%d' % n, 'file_id': prefix + hexid(n)}


class FakeAPI:
    """folder_content(node, cursor) over {node: [page, page...]}; records the visited nodes."""
    def __init__(self, tree):
        self.tree, self.calls = tree, []

    def folder_content(self, node_id, cursor=None):
        self.calls.append((node_id, cursor))
        pages = self.tree[node_id]
        index = 0 if cursor is None else int(cursor)
        return {'items': pages[index], 'next_cursor': str(index + 1) if index + 1 < len(pages) else ''}


TREE = {
    'root': [[folder('Recordings', 'n_system_1'), folder('Personal', 'n_p'), folder('Oracle', 'n_o')]],
    'n_system_1': [[]],
    'n_p': [[folder('Work', 'n_pw'), folder('Home', 'n_ph'), container(1)]],
    'n_pw': [[container(2), folder('Call 3', 'n_c3')]],   # n_c3: container whose id does not carry the recording id
    'n_c3': [[rec(3, 'f_'), rec(7)]],   # two file entries: both count
    'n_ph': [[]],
    'n_o': [[container(4), container(5)]],
}


class FolderScanTests(unittest.TestCase):
    def test_listing_shows_real_folders_only_and_counts_recordings(self):
        tree, ids, _ = folders.scan(FakeAPI(TREE))
        self.assertEqual([f['path'] for f in tree], ['Recordings', 'Personal', 'Personal/Work', 'Personal/Home', 'Oracle'])
        self.assertEqual({f['path']: (f['recordings'], f['subfolders']) for f in tree},
                         {'Recordings': (0, 0), 'Personal': (1, 2), 'Personal/Work': (3, 0),
                          'Personal/Home': (0, 0), 'Oracle': (2, 0)})
        self.assertEqual(ids, {})

    def test_selected_folder_includes_descendants_and_skips_other_branches(self):
        api = FakeAPI(TREE)
        self.assertEqual(folders.recording_ids(api, ['Personal']), {hexid(1), hexid(2), hexid(3), hexid(7)})
        visited = [node for node, _ in api.calls]
        self.assertNotIn('n_o', visited)
        self.assertNotIn('on_w_' + hexid(1), visited)   # single-entry recording containers need no request

    def test_recording_containers_are_identified_by_id_without_requests(self):
        api = FakeAPI(TREE)
        self.assertEqual(folders.recording_ids(api, ['Oracle']), {hexid(4), hexid(5)})
        self.assertEqual([node for node, _ in api.calls], ['root', 'n_o'])

    def test_nested_path_is_case_insensitive_and_visits_only_that_branch(self):
        api = FakeAPI(TREE)
        self.assertEqual(folders.recording_ids(api, ['personal / WORK']), {hexid(2), hexid(3), hexid(7)})
        visited = [node for node, _ in api.calls]
        self.assertNotIn('n_ph', visited)
        self.assertNotIn('n_o', visited)

    def test_a_single_recording_can_be_selected_by_its_path(self):
        self.assertEqual(folders.recording_ids(FakeAPI(TREE), ['Personal/Work/Call 3']), {hexid(3), hexid(7)})

    def test_multiple_folders_are_unioned(self):
        self.assertEqual(folders.recording_ids(FakeAPI(TREE), ['Personal/Work', 'Oracle']),
                         {hexid(2), hexid(3), hexid(7), hexid(4), hexid(5)})

    def test_unknown_folder_fails_closed(self):
        for selected in (['Nope'], ['Personal', 'Nope'], ['Personal/Nope']):
            with self.subTest(selected=selected), self.assertRaisesRegex(ValueError, '^FOLDER_NOT_FOUND$'):
                folders.recording_ids(FakeAPI(TREE), selected)

    def test_next_cursor_pages_are_followed(self):
        tree = dict(TREE, n_o=[[container(4)], [container(5)], [container(6)]])
        api = FakeAPI(tree)
        self.assertEqual(folders.recording_ids(api, ['Oracle']), {hexid(4), hexid(5), hexid(6)})
        self.assertEqual([c for c in api.calls if c[0] == 'n_o'], [('n_o', None), ('n_o', '1'), ('n_o', '2')])

    def test_repeating_cursor_or_duplicate_entries_fail_closed(self):
        class Stuck(FakeAPI):
            def folder_content(self, node_id, cursor=None):
                if node_id != 'n_o':
                    return super().folder_content(node_id, cursor)
                return {'items': [container(4)], 'next_cursor': 'same'}
        with self.assertRaisesRegex(ValueError, '^FOLDER_PAGINATION$'):
            folders.recording_ids(Stuck(TREE), ['Oracle'])

        class IgnoresCursor(FakeAPI):
            def folder_content(self, node_id, cursor=None):
                if node_id != 'n_o':
                    return super().folder_content(node_id, cursor)
                return {'items': [container(4)], 'next_cursor': 'a' if cursor is None else ''}
        with self.assertRaisesRegex(ValueError, '^FOLDER_PAGINATION$'):
            folders.recording_ids(IgnoresCursor(TREE), ['Oracle'])

    def test_malformed_entries_and_runaway_trees_fail_closed(self):
        bad = dict(TREE, root=[[{'type': 1, 'name': '', 'node_id': 'n_x'}]])
        with self.assertRaisesRegex(ValueError, '^FOLDER_SCHEMA$'):
            folders.scan(FakeAPI(bad))
        deep = {'root': [[folder('d0', 'n_0')]]}
        for i in range(folders.MAX_DEPTH + 2):
            deep['n_%d' % i] = [[folder('d%d' % (i + 1), 'n_%d' % (i + 1))]]
        with self.assertRaisesRegex(ValueError, '^FOLDER_TREE_TOO_LARGE$'):
            folders.scan(FakeAPI(deep))
        with patch.object(folders, 'MAX_NODES', 3), self.assertRaisesRegex(ValueError, '^FOLDER_TREE_TOO_LARGE$'):
            folders.scan(FakeAPI(TREE))

    def test_each_recording_maps_to_its_deepest_selected_folder(self):
        self.assertEqual(folders.recording_folders(FakeAPI(TREE), ['Personal/Work', 'Oracle']),
                         {hexid(2): 'Personal/Work', hexid(3): 'Personal/Work', hexid(7): 'Personal/Work',
                          hexid(4): 'Oracle', hexid(5): 'Oracle'})
        both = folders.recording_folders(FakeAPI(TREE), ['personal', 'Personal/Work'])  # parent + child: child wins
        self.assertEqual((both[hexid(1)], both[hexid(2)]), ('Personal', 'Personal/Work'))

    def test_normalize_and_core_id(self):
        self.assertEqual(folders.normalize(' Personal , Oracle/Sub ,personal,'), ['Personal', 'Oracle/Sub'])
        self.assertEqual(folders.normalize(['A / B', 'a/b', '']), ['A/B'])
        self.assertEqual(folders.normalize(None), [])
        for bad in (5, ['ok', 3], {'a': 1}):
            with self.assertRaisesRegex(ValueError, '^FOLDERS_SETTING_INVALID$'):
                folders.normalize(bad)
        self.assertEqual(folders.core_id('of_' + hexid(7)), hexid(7))
        self.assertEqual(folders.core_id('f_' + hexid(7)), hexid(7))
        self.assertIsNone(folders.core_id(''))
        self.assertIsNone(folders.core_id(None))


class FakeMCP:
    def __init__(self, rows):
        self.rows = rows

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass

    def call(self, name, args):
        return {'data': self.rows, 'page': args['page']}


class ProviderFilterTests(unittest.TestCase):
    ROWS = [{'id': 'of_' + hexid(n), 'name': 'R%d' % n} for n in (1, 2, 4, 9)] + [{'id': 'f_' + hexid(3), 'name': 'R3'}]

    def native(self, settings):
        patcher = patch.object(provider, 'MCPTransport', return_value=FakeMCP(self.ROWS))
        patcher.start()
        self.addCleanup(patcher.stop)
        return provider.NativePlaud(settings)

    def test_no_selection_returns_everything_without_touching_the_web_api(self):
        with patch('plaud_obsidian.workspace_api.WorkspaceAPI', side_effect=AssertionError('no web API')):
            for value in (None, [], '', ' , '):
                native = self.native({'folders': value})
                self.assertEqual(len(native.list_records()), 5)
                self.assertIsNone(native.folder_filter)

    def test_selection_keeps_only_recordings_in_the_folders(self):
        with patch('plaud_obsidian.workspace_api.WorkspaceAPI', return_value=FakeAPI(TREE)):
            native = self.native({'folders': ['Personal']})
            kept = [r['id'] for r in native.list_records()]
        self.assertEqual(kept, ['of_' + hexid(1), 'of_' + hexid(2), 'f_' + hexid(3)])
        self.assertEqual(native.folder_filter, {'folders': ['Personal'], 'recordings_in_folders': 4, 'selected': 3,
                                                'not_in_mcp_inventory': 1})  # recording 7 is a second file the MCP does not list

    def test_kept_records_carry_their_folder_and_read_record_keeps_it(self):
        with patch('plaud_obsidian.workspace_api.WorkspaceAPI', return_value=FakeAPI(TREE)):
            native = self.native({'folders': ['Personal/Work', 'Oracle']})
            kept = native.list_records()
        self.assertEqual({r['id']: r['folder'] for r in kept},
                         {'of_' + hexid(2): 'Personal/Work', 'f_' + hexid(3): 'Personal/Work', 'of_' + hexid(4): 'Oracle'})
        native.transport = SimpleNamespace(call=lambda name, args: {'id': args['file_id'], 'name': 'T'})
        self.assertEqual(native.read_record(kept[0])['folder'], 'Personal/Work')
        self.assertNotIn('folder', native.read_record({'id': 'of_' + hexid(9)}))

    def test_recordings_missing_from_the_inventory_are_reported_not_hidden(self):
        with patch('plaud_obsidian.workspace_api.WorkspaceAPI', return_value=FakeAPI(TREE)):
            native = self.native({'folders': 'Oracle'})  # comma-separated string form
            kept = [r['id'] for r in native.list_records()]
        self.assertEqual(kept, ['of_' + hexid(4)])
        assert native.folder_filter is not None
        self.assertEqual(native.folder_filter['not_in_mcp_inventory'], 1)

    def test_selected_but_unresolvable_never_falls_back_to_importing_everything(self):
        with patch('plaud_obsidian.workspace_api.WorkspaceAPI', return_value=FakeAPI(TREE)):
            with self.assertRaisesRegex(ValueError, '^FOLDER_NOT_FOUND$'):
                self.native({'folders': ['Missing']}).list_records()
        broken = SimpleNamespace(folder_content=lambda *a: (_ for _ in ()).throw(RuntimeError('IMAGE_WEB_LOGIN_REQUIRED')))
        with patch('plaud_obsidian.workspace_api.WorkspaceAPI', return_value=broken):
            with self.assertRaisesRegex(RuntimeError, '^IMAGE_WEB_LOGIN_REQUIRED$'):
                self.native({'folders': ['Personal']}).list_records()


class OutputPathTests(unittest.TestCase):
    def test_notes_go_under_output_folder_year_month_and_none_keeps_the_old_layout(self):
        from plaud_obsidian import engine
        out = Path(tempfile.mkdtemp()).resolve()
        rec = {'id': 'of_' + hexid(1), 'title': 'T', 'start_at': '2026-03-05T10:00:00Z'}
        self.assertEqual(engine.readable_target(out, rec, 'Summary').parent, out / '2026' / '03')
        self.assertEqual(engine.readable_target(out, dict(rec, folder='Oracle'), 'Summary').parent, out / 'Oracle' / '2026' / '03')
        self.assertEqual(engine.readable_target(out, dict(rec, folder='Personal/Work'), 'Summary').parent,
                         out / 'Personal' / 'Work' / '2026' / '03')
        self.assertEqual(engine.readable_target(out, dict(rec, folder='X', start_at=None), 'Summary').parent, out / 'X' / '날짜 미상')

    def test_folder_names_cannot_escape_the_output_folder(self):
        from plaud_obsidian import engine
        self.assertEqual(engine.folder_parts('../a:b/..'), ('이름 없음', 'a b', '이름 없음'))
        self.assertEqual(engine.folder_parts(None), ())


class Context:
    def __init__(self, **values):
        self.values = values

    def set_config(self, key, value):
        self.values[key] = value


class FolderCommandTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('plaud_folder_entry_test', Path(__file__).resolve().parents[1] / '__init__.py')
        assert spec is not None and spec.loader is not None
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        patcher = patch('plaud_obsidian.workspace_api.WorkspaceAPI', return_value=FakeAPI(TREE))
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_command(self, ctx, argv, config=None):
        args = self.module.parser().parse_args(['folders', *argv])
        with patch.object(self.module, 'settings', return_value=dict(config or {'folders': []})), patch.object(self.module, 'paths'):
            return json.loads(self.module.execute(ctx, args))

    def test_listing_shows_tree_and_current_selection(self):
        out = self.run_command(Context(), [], {'folders': ['Oracle']})
        self.assertEqual(out['selected'], ['Oracle'])
        self.assertEqual([f['path'] for f in out['folders']], ['Recordings', 'Personal', 'Personal/Work', 'Personal/Home', 'Oracle'])
        self.assertIn('selected folders', out['import_scope'])

    def test_set_saves_canonical_names_for_several_folders(self):
        ctx = Context()
        out = self.run_command(ctx, ['--set', 'personal', 'ORACLE'])
        self.assertEqual(ctx.values['folders'], ['Personal', 'Oracle'])
        self.assertEqual(out['selected'], ['Personal', 'Oracle'])

    def test_set_with_unknown_folder_saves_nothing(self):
        ctx = Context(folders=['Oracle'])
        out = self.run_command(ctx, ['--set', 'Personal', 'Nope'])
        self.assertEqual((out['success'], out['error'], out['unknown']), (False, 'FOLDER_NOT_FOUND', ['Nope']))
        self.assertIn('Personal/Work', out['available'])
        self.assertEqual(ctx.values['folders'], ['Oracle'])

    def test_clear_returns_to_importing_everything(self):
        ctx = Context(folders=['Oracle'])
        out = self.run_command(ctx, ['--clear'])
        self.assertEqual((ctx.values['folders'], out['import_scope']), ([], 'all'))

    def test_bad_arguments_are_rejected_before_any_request(self):
        with self.assertRaisesRegex(ValueError, '^INVALID_COMMAND$'):
            self.module.parser().parse_args(['folders', '--set'])


if __name__ == '__main__':
    unittest.main()
