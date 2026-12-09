"""Manual PLAUD import plugin. No hooks and no scheduler."""
import argparse
import json
from pathlib import Path
import shlex
import shutil
import sys

# Hermes imports directory plugins under an isolated namespace.
if str(Path(__file__).parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).parent))
from plaud_obsidian.engine import paths, safe_error, sync, sync_existing_media
from plaud_obsidian.mcp_transport import find_node
from plaud_obsidian.provider import NativePlaud
from plaud_obsidian.translation import Translator, register_task


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError('INVALID_COMMAND')


def parser(existing=None):
    p = existing or Parser(prog='plaud', add_help=False)
    commands = p.add_subparsers(dest='action', required=True)
    configure = commands.add_parser('configure', add_help=False)
    configure.add_argument('--vault', required=True)
    configure.add_argument('--output', required=True)
    for name in ('status', 'login', 'sync', 'image-login', 'images', 'folders', 'local-sync', 'speakers', 'local-config', 'local-audio'):
        command = commands.add_parser(name, add_help=False)
        if name == 'local-sync':
            command.add_argument('--limit', type=int)
        if name == 'local-audio':
            command.add_argument('--record', nargs='+', dest='records', metavar='RECORD_ID',
                                 help='Only these record ids (default: every local Transcript note)')
        if name == 'local-config':
            command.add_argument('--set', nargs='+', dest='destinations', metavar='FOLDER=VAULT_PATH',
                                 help='PLAUD folder name = existing Obsidian vault directory (e.g. Oracle=/path/to/vault)')
        if name == 'speakers':
            command.add_argument('--set', nargs='+', dest='set_names', metavar='NOTE S1=NAME',
                                 help='Transcript note path followed by S1=이름 pairs')
        if name == 'folders':
            command.add_argument('--set', nargs='+', dest='set_folders', metavar='FOLDER')
            command.add_argument('--clear', action='store_true')
        if name == 'login':
            command.add_argument('--aside', action='store_true',
                                 help='Emit an OAuth URL for the Aside browser and wait for user approval')
    return p


def settings(ctx):
    from hermes_constants import get_hermes_home
    state = get_hermes_home() / 'plugin-data' / 'hermes-plaud'
    return {'vault': ctx.get_config('vault', ''), 'output': ctx.get_config('output', ''),
            'aside_profile': ctx.get_config('aside_profile', ''),
            'folders': ctx.get_config('folders', []),
            'local': ctx.get_config('local', {}),
            'state': str(state), 'runtime': str(state / 'runtime'),
            'node': find_node() or 'missing-node'}


def folder_command(ctx, config, args):
    """List My files folders, save the import selection (--set), or import everything again (--clear)."""
    from plaud_obsidian.folders import key, normalize, scan
    from plaud_obsidian.workspace_api import WorkspaceAPI
    if args.clear:
        ctx.set_config('folders', [])
        return {'selected': [], 'import_scope': 'all'}
    tree, _, _ = scan(WorkspaceAPI(config))
    known = {key(item['path']): item['path'] for item in tree}
    selected = normalize(args.set_folders if args.set_folders else config.get('folders'))
    unknown = [name for name in selected if key(name) not in known]
    if args.set_folders:
        if unknown:
            return {'success': False, 'error': 'FOLDER_NOT_FOUND', 'unknown': unknown, 'available': list(known.values())}
        selected = [known[key(name)] for name in selected]
        ctx.set_config('folders', selected)
    return {'selected': selected, 'import_scope': 'selected folders and their subfolders' if selected else 'all',
            'unknown_in_settings': unknown, 'folders': tree}


def execute(ctx, args):
    try:
        if args.action == 'configure':
            vault = Path(args.vault).resolve()
            # Validate before persisting either setting. Runtime state need not exist yet.
            paths(dict(settings(ctx), vault=str(vault), output=args.output))
            ctx.set_config('vault', str(vault))
            ctx.set_config('output', args.output)
            return json.dumps({'configured': True, 'vault': str(vault), 'output': args.output}, ensure_ascii=False)
        config = settings(ctx)
        if args.action == 'status':
            return json.dumps({'vault': config['vault'], 'output': config['output'],
                               'manual_only': True, 'runtime_installed': (Path(config['runtime']) /
                               'node_modules/@plaud-ai/mcp/package.json').is_file()}, ensure_ascii=False)
        paths(config)
        if args.action == 'login' and getattr(args, 'aside', False):
            from plaud_obsidian.aside_login import run_login
            return json.dumps({'authenticated': run_login(config) == 0})
        if args.action == 'folders':
            return json.dumps(folder_command(ctx, config, args), ensure_ascii=False)
        if args.action == 'image-login':
            from plaud_obsidian.web_media import open_login
            return json.dumps(open_login(config))
        if args.action == 'images':
            return json.dumps(sync_existing_media(config), ensure_ascii=False)
        if args.action == 'local-config':
            local = dict(config.get('local') or {})
            dests = dict(local.get('destinations') or {})
            for pair in args.destinations or []:
                name, _, path = pair.partition('=')
                if not name or not Path(path).is_absolute() or not Path(path).is_dir():
                    return json.dumps({'success': False, 'error': 'LOCAL_DESTINATION_INVALID', 'item': name})
                dests[name] = str(Path(path).resolve())
            if args.destinations:
                ctx.set_config('local', {**local, 'destinations': dests})
            return json.dumps({'destinations': dests}, ensure_ascii=False)
        if args.action == 'speakers':
            from plaud_obsidian.local_pipeline import local_settings, sync_all_names
            from plaud_obsidian.engine import atomic_write
            from plaud_obsidian import speakers as names
            local, dests = local_settings(config)
            if args.set_names:
                note = Path(args.set_names[0])
                text = note.read_text(encoding='utf-8')
                for pair in args.set_names[1:]:
                    speaker_id, _, name = pair.partition('=')
                    text = names.set_name(text, speaker_id, name)
                atomic_write(note, text.encode('utf-8'))
            outputs = [(vault / local['output']) for vault in dests.values() if (vault / local['output']).is_dir()]
            return json.dumps({'notes_updated': sync_all_names(outputs)})
        if args.action == 'local-audio':
            from plaud_obsidian.local_pipeline import local_settings, attach_audio
            config['folders'] = list(local_settings(config)[1])
            with NativePlaud(config) as source:
                return json.dumps(attach_audio(config, source, only=set(args.records or [])), ensure_ascii=False)
        if args.action == 'local-sync':
            from plaud_obsidian.local_pipeline import local_settings, local_sync
            config['folders'] = list(local_settings(config)[1])
            with NativePlaud(config) as source:
                return json.dumps(local_sync(config, source, limit=args.limit), ensure_ascii=False)
        with NativePlaud(config) as source:
            if args.action == 'login':
                return json.dumps(source.login())
            translator = Translator(ctx.llm.complete_structured, config['state'])
            report = sync(config, source, translator)
            if getattr(source, 'folder_filter', None):
                report['folder_filter'] = source.folder_filter
        return json.dumps(report, ensure_ascii=False)
    except Exception as exc:
        return json.dumps({'success': False, 'error': safe_error(exc)})


def register(ctx):
    register_task(ctx)
    def command(raw_args):
        try:
            # posix=False preserves Windows backslashes; strip surrounding quotes only.
            tokens = [t[1:-1] if len(t) > 1 and t[0] == t[-1] and t[0] in '\"\'' else t
                      for t in shlex.split(raw_args, posix=False)]
            return execute(ctx, parser().parse_args(tokens))
        except Exception as exc:
            return json.dumps({'success': False, 'error': safe_error(exc)})
    ctx.register_command('plaud', command, description='수동 PLAUD 원문·전체 한국어 번역 Import',
                         args_hint='configure|status|login|sync|image-login|images|folders|local-sync|speakers|local-config|local-audio', argument_mode='text')
    ctx.register_cli_command('plaud', 'Manual PLAUD to Obsidian import', parser,
                             lambda args: print(execute(ctx, args)))
