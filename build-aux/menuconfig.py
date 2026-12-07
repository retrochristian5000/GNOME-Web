#!/usr/bin/env python3
"""Local build configuration; no downloads, dependency probes or shell evaluation."""

import json
import os
from pathlib import Path
import sys
import tempfile

FEATURE = ('inherit', 'auto', 'enabled', 'disabled')
BOOLEAN = ('inherit', 'true', 'false')
# key, label, allowed choices (None means free text), default
OPTIONS = (
    ('provider', 'WebKitGTK provider', ('system', 'fork'), 'system'),
    ('jobs', 'Parallel build jobs', None, '2'),
    ('updates', 'Git source updates', ('inherit', 'auto', '1', '0'), 'inherit'),
    ('tests', 'Run tests after compilation', ('yes', 'no'), 'no'),
    ('developer_mode', 'Developer mode', BOOLEAN, 'inherit'),
    ('tech_preview', 'Technology Preview branding', BOOLEAN, 'inherit'),
    ('profile', 'Application ID profile (empty = inherit)', None, ''),
    ('unit_tests', 'Compile unit tests', FEATURE, 'inherit'),
    ('granite', 'Granite desktop integration', FEATURE, 'inherit'),
    ('man-pages', 'Manual pages', FEATURE, 'inherit'),
    ('ruffle', 'Ruffle Desktop', FEATURE, 'inherit'),
    ('ruffle-web', 'Ruffle Web', FEATURE, 'inherit'),
    ('ruffle-web-dir', 'Ruffle Web assets (empty = inherit)', None, ''),
    ('php-diagnostics', 'PHP diagnostics', FEATURE, 'inherit'),
    ('legacy-curl', 'Legacy libcurl backend', FEATURE, 'inherit'),
    ('legacy-git', 'Legacy libgit2 backend', FEATURE, 'inherit'),
    ('prefix', 'GNOME Web installation prefix (empty = inherit)', None, ''),
    ('objc-arc', 'Objective-C automatic reference counting (Darwin)', FEATURE, 'inherit'),
)


def validate(key, value):
    entry = next((entry for entry in OPTIONS if entry[0] == key), None)
    if entry is None or not isinstance(value, str) or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError(f'Invalid setting: {key}')
    choices = entry[2]
    if choices is not None and value not in choices:
        raise ValueError(f'Invalid value for {key}: {value}')
    if key == 'jobs' and (not value.isascii() or not value.isdecimal() or not 1 <= int(value) <= 1024):
        raise ValueError('Jobs must be an integer from 1 to 1024.')
    if key == 'ruffle-web-dir' and value and not Path(value).is_absolute():
        raise ValueError('Ruffle Web assets must use an absolute path.')
    if key == 'prefix' and value and not Path(value).is_absolute():
        raise ValueError('GNOME Web installation prefix must be an absolute path.')
    return value


def load(path):
    state = {key: default for key, _, _, default in OPTIONS}
    if path.exists():
        data = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            raise ValueError('Configuration must be a JSON object.')
        state.update({key: validate(key, value) for key, value in data.items()})
    return state


def save(path, state):
    state = {key: validate(key, value) for key, value in state.items()}
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(state, stream, indent=2)
            stream.write('\n')
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def build_args(state, args, environment):
    launcher = ['--webkit-fork' if state['provider'] == 'fork' else '--system-webkit',
                '--jobs', state['jobs'], '--test' if state['tests'] == 'yes' else '--no-test']
    if not environment.get('WHP_SOURCE_UPDATE'):
        if state['updates'] == '1':
            launcher.append('--update')
        elif state['updates'] == '0':
            launcher.append('--no-update')
    meson = [f'-D{key}={state[key]}' for key, _, _, _ in OPTIONS[4:]
             if state[key] not in ('inherit', '')]
    if '--' in args:
        index = args.index('--')
        explicit = args[index + 1:]
        # Avoid duplicate definitions and let explicit flags override saved settings.
        def option_key(arg):
            if arg.startswith('-D') and '=' in arg:
                return arg[2:].split('=', 1)[0]
            if arg.startswith('--') and '=' in arg:
                return arg[2:].split('=', 1)[0].replace('-', '_')
            return None

        explicit_keys = {option_key(arg) for arg in explicit}
        meson = [arg for arg in meson if option_key(arg) not in explicit_keys]
        return launcher + args[:index] + ['--'] + meson + explicit
    return launcher + args + ['--'] + meson


def menu(path, state):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError('menuconfig requires an interactive terminal.')
    while True:
        print('\nGNOME Web build configuration')
        print('  Select a number to edit; s saves and exits; q discards and exits.')
        for number, (key, label, _, _) in enumerate(OPTIONS, 1):
            if number == 5:
                print('\n  Meson options (inherit keeps Meson defaults or cached values)')
            print(f'  {number:2}. {label}: {state[key] or "inherit"}')
        selection = input('Selection: ').strip().lower()
        if selection == 'q':
            return
        if selection == 's':
            save(path, state)
            print(f'Saved configuration: {path}')
            return
        if not selection.isascii() or not selection.isdecimal() or not 1 <= int(selection) <= len(OPTIONS):
            print('Choose a listed option, s or q.')
            continue
        key, label, choices, _ = OPTIONS[int(selection) - 1]
        if choices:
            print('Choices: ' + ', '.join(choices))
        value = input(f'{label} [{state[key]}]: ').strip()
        if not value and key not in ('profile', 'ruffle-web-dir', 'prefix'):
            continue
        try:
            state[key] = validate(key, value)
        except ValueError as error:
            print(error)


def main():
    root = Path(__file__).resolve().parent.parent
    path = root / '_build' / 'menuconfig.json'
    try:
        state = load(path)
        if sys.argv[1:] == ['menu']:
            menu(path, state)
        elif len(sys.argv) >= 2 and sys.argv[1] == 'build':
            args = build_args(state, sys.argv[2:], os.environ)
            os.environ['EPHY_MENUCONFIG_APPLIED'] = '1'
            os.execv('/bin/sh', ['sh', str(root / 'build.sh'), *args])
        else:
            raise ValueError('Expected menu or build command.')
    except (OSError, ValueError, EOFError, KeyboardInterrupt) as error:
        print(f'Error: {error or "Configuration cancelled."}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
