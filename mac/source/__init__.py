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
    for name in ('status', 'login', 'sync', 'image-login', 'images'):
        command = commands.add_parser(name, add_help=False)
        if name == 'login':
            command.add_argument('--aside', action='store_true',
                                 help='Emit an OAuth URL for the Aside browser and wait for user approval')
    return p


def settings(ctx):
    from hermes_constants import get_hermes_home
    state = get_hermes_home() / 'plugin-data' / 'hermes-plaud'
    return {'vault': ctx.get_config('vault', ''), 'output': ctx.get_config('output', ''),
            'aside_profile': ctx.get_config('aside_profile', ''),
            'state': str(state), 'runtime': str(state / 'runtime'),
            'node': find_node() or 'missing-node'}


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
        if args.action == 'image-login':
            from plaud_obsidian.web_media import open_login
            return json.dumps(open_login(config))
        if args.action == 'images':
            return json.dumps(sync_existing_media(config), ensure_ascii=False)
        with NativePlaud(config) as source:
            if args.action == 'login':
                return json.dumps(source.login())
            translator = Translator(ctx.llm.complete_structured, config['state'])
            report = sync(config, source, translator)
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
                         args_hint='configure|status|login|sync|image-login|images', argument_mode='text')
    ctx.register_cli_command('plaud', 'Manual PLAUD to Obsidian import', parser,
                             lambda args: print(execute(ctx, args)))
