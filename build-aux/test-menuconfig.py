#!/usr/bin/env python3
"""Offline keyboard regression tests for the menuconfig UI."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "menuconfig", Path(__file__).with_name("menuconfig.py"))
menu = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(menu)


class FakeScreen:
    def __init__(self, keys, size=(12, 80)):
        self.keys = iter(keys)
        self.size = size

    def get_wch(self):
        return next(self.keys)

    def getmaxyx(self):
        return self.size

    def erase(self):
        pass

    def refresh(self):
        pass

    def keypad(self, enabled):
        pass

    def addnstr(self, *args):
        pass

    def addstr(self, *args):
        pass

    def move(self, *args):
        pass


@unittest.skipIf(menu.curses is None, "Python curses unavailable")
class KeyboardTests(unittest.TestCase):
    def setUp(self):
        self.c = menu.curses
        self.state = {key: default for key, _, _, default in menu.OPTIONS}
        cursor = patch.object(menu, "cursor_visibility")
        cursor.start()
        self.addCleanup(cursor.stop)

    def test_arrows_and_save(self):
        screen = FakeScreen([self.c.KEY_RIGHT, self.c.KEY_DOWN,
                             self.c.KEY_DOWN, self.c.KEY_RIGHT, "s"])
        self.assertTrue(menu.keyboard_menu(screen, self.state))
        self.assertEqual(self.state["provider"], "fork")
        self.assertEqual(self.state["updates"], "auto")

    def test_backspace_variants_and_cursor(self):
        screen = FakeScreen(["\b", "\x7f", self.c.KEY_BACKSPACE,
                             "1", "2", self.c.KEY_LEFT, "0", "\n"])
        self.assertEqual(menu.edit_text(screen, "Jobs", "999", "jobs"), "102")

    def test_delete_home_end(self):
        screen = FakeScreen([self.c.KEY_HOME, self.c.KEY_DC, self.c.KEY_END,
                             "4", "\n"])
        self.assertEqual(menu.edit_text(screen, "Jobs", "12", "jobs"), "24")

    def test_invalid_then_corrected(self):
        screen = FakeScreen(["\x15", "0", "\n", "\x7f", "8", "\n"])
        self.assertEqual(menu.edit_text(screen, "Jobs", "2", "jobs"), "8")

    def test_escape_cancels_text_edit(self):
        screen = FakeScreen(["\x15", "9", "\x1b"])
        self.assertEqual(menu.edit_text(screen, "Jobs", "2", "jobs"), "2")

    def test_scrolling_and_discard(self):
        screen = FakeScreen([self.c.KEY_END, self.c.KEY_RIGHT, "q"], (8, 32))
        self.assertFalse(menu.keyboard_menu(screen, self.state))
        self.assertEqual(self.state["objcpp-arc"], "auto")


if __name__ == "__main__":
    unittest.main()
