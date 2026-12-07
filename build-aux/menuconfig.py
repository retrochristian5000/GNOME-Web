#!/usr/bin/env python3
"""Local build configuration; no downloads, dependency probes or shell evaluation."""

import json
import os
from pathlib import Path
import sys
import tempfile

try:
    import curses
except ImportError:
    curses = None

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
    ('objcpp-arc', 'Objective-C++ automatic reference counting (Darwin)', FEATURE, 'inherit'),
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


def line_menu(path, state):
    # Retain a numbered fallback for terminals without curses/terminfo.
    try:
        import readline  # Enables editing in input() on supported Python builds.
    except ImportError:
        pass
    while True:
        print('\nGNOME Web build configuration')
        print('  Select a number to edit; s saves and exits; q discards and exits.')
        for number, (key, label, _, _) in enumerate(OPTIONS, 1):
            if number == 5:
                print('\n  Meson options (inherit uses the default for this configuration)')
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



def draw_line(screen, row, text, attr=0, column=0):
    height, width = screen.getmaxyx()
    if row < 0 or row >= height or column < 0 or column >= width - 1:
        return
    try:
        screen.addnstr(row, column, text, width - column - 1, attr)
    except curses.error:
        # A terminal resize or a wide Unicode character can reach the edge.
        pass


def cursor_visibility(visible):
    try:
        curses.curs_set(visible)
    except curses.error:
        pass


def edit_text(screen, label, original, setting):
    """Edit a local draft; Escape leaves the stored setting unchanged."""
    chars = list(original)
    cursor = len(chars)
    status = ''
    cursor_visibility(1)
    try:
        while True:
            screen.erase()
            height, width = screen.getmaxyx()
            draw_line(screen, 0, label, curses.A_BOLD)
            draw_line(screen, 1, 'Enter: apply   Esc: cancel   Ctrl-U: clear')
            draw_line(screen, 2, 'Left/Right, Home/End, Backspace/Delete')
            # Keep the insertion point visible, including in narrow terminals.
            # Use a conservative two cells per code point for wide characters.
            available = max(1, (width - 5) // 2)
            start = max(0, cursor - available + 1)
            draw_line(screen, 4, '> ' + ''.join(chars[start:start + available]))
            draw_line(screen, 6, status, curses.A_BOLD)
            if height > 4 and width > 3:
                try:
                    # getyx after drawing the prefix gives the actual cell width.
                    screen.move(4, 2)
                    before = ''.join(chars[start:cursor])
                    if before:
                        screen.addstr(before)
                except curses.error:
                    pass
            screen.refresh()
            key = screen.get_wch()
            if key == curses.KEY_RESIZE:
                continue
            if key == '\x1b':
                return original
            if key in ('\n', '\r', curses.KEY_ENTER):
                try:
                    return validate(setting, ''.join(chars))
                except ValueError as error:
                    status = str(error)
                    continue
            if key == curses.KEY_LEFT:
                cursor = max(0, cursor - 1)
            elif key == curses.KEY_RIGHT:
                cursor = min(len(chars), cursor + 1)
            elif key in (curses.KEY_HOME, '\x01'):
                cursor = 0
            elif key in (curses.KEY_END, '\x05'):
                cursor = len(chars)
            elif key in (curses.KEY_BACKSPACE, '\b', '\x7f'):
                if cursor:
                    del chars[cursor - 1]
                    cursor -= 1
            elif key == curses.KEY_DC:
                if cursor < len(chars):
                    del chars[cursor]
            elif key == '\x15':
                chars.clear()
                cursor = 0
            elif isinstance(key, str) and key.isprintable():
                chars.insert(cursor, key)
                cursor += 1
            status = ''
    finally:
        cursor_visibility(0)


def cycle_choice(choices, value, direction):
    return choices[(choices.index(value) + direction) % len(choices)]


def keyboard_menu(screen, state):
    """Return True to save; False to discard all changes."""
    screen.keypad(True)
    cursor_visibility(0)
    selected = 0
    top = 0
    while True:
        screen.erase()
        height, width = screen.getmaxyx()
        page = max(1, height - 5)
        if selected < top:
            top = selected
        elif selected >= top + page:
            top = selected - page + 1
        top = max(0, min(top, max(0, len(OPTIONS) - page)))
        draw_line(screen, 0, 'GNOME Web build configuration', curses.A_BOLD)
        draw_line(screen, 1, 'Up/Down: select   Left/Right: change   Enter: edit')
        for offset, (key, label, choices, _) in enumerate(OPTIONS[top:top + page]):
            index = top + offset
            marker = '> ' if index == selected else '  '
            # Reserve space for the value so long labels do not hide it.
            value = state[key] or 'inherit'
            room = max(1, width - len(value) - 7)
            row = marker + label[:room] + ': ' + value
            draw_line(screen, offset + 2, row, curses.A_REVERSE if index == selected else 0)
        draw_line(screen, height - 3, f'Option {selected + 1}/{len(OPTIONS)}')
        draw_line(screen, height - 2, 's: save and exit   q/Esc: discard and exit')
        screen.refresh()
        pressed = screen.get_wch()
        if pressed == curses.KEY_RESIZE:
            continue
        if pressed in ('q', 'Q', '\x1b'):
            return False
        if pressed in ('s', 'S'):
            return True
        if pressed == curses.KEY_UP:
            selected = (selected - 1) % len(OPTIONS)
        elif pressed == curses.KEY_DOWN:
            selected = (selected + 1) % len(OPTIONS)
        elif pressed == curses.KEY_HOME:
            selected = 0
        elif pressed == curses.KEY_END:
            selected = len(OPTIONS) - 1
        elif pressed == curses.KEY_PPAGE:
            selected = max(0, selected - page)
        elif pressed == curses.KEY_NPAGE:
            selected = min(len(OPTIONS) - 1, selected + page)
        elif pressed in (curses.KEY_LEFT, curses.KEY_RIGHT, '\n', '\r', curses.KEY_ENTER):
            key, label, choices, _ = OPTIONS[selected]
            if choices:
                direction = -1 if pressed == curses.KEY_LEFT else 1
                state[key] = cycle_choice(choices, state[key], direction)
            elif pressed in ('\n', '\r', curses.KEY_ENTER):
                state[key] = edit_text(screen, label, state[key], key)


def menu(path, state):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError('menuconfig requires an interactive terminal.')
    if curses is None or os.environ.get('TERM', '') in ('', 'dumb'):
        line_menu(path, state)
        return

    # Work on a copy so quitting never changes the caller's saved state.
    draft = state.copy()
    try:
        saved = curses.wrapper(keyboard_menu, draft)
    except curses.error:
        print('Terminal does not support the full-screen menu; using numbered input.')
        line_menu(path, state)
        return
    if saved:
        save(path, draft)
        print(f'Saved configuration: {path}')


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
