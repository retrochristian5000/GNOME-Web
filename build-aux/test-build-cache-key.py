#!/usr/bin/env python3
"""Offline regression tests for ordered application flag fingerprints."""
import importlib.util
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    "cache_key", Path(__file__).with_name("build-cache-key.py"))
cache = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cache)


class FlagCacheTests(unittest.TestCase):
    def key(self, *args):
        return cache.application_key("test-environment", args)

    def test_identical_inputs(self):
        self.assertEqual(self.key("-Dobjcpp-arc=enabled"),
                         self.key("-Dobjcpp-arc=enabled"))

    def test_arc_toggle_and_removal(self):
        self.assertEqual(len({self.key(), self.key("-Dobjcpp-arc=enabled"),
                              self.key("-Dobjcpp-arc=disabled")}), 3)

    def test_language_specific_flags(self):
        self.assertNotEqual(self.key("-Dobjcpp_args=-fobjc-arc"),
                            self.key("-Dobjc_args=-fobjc-arc"))

    def test_order_preserved(self):
        self.assertNotEqual(self.key("-Dc_args=-O0", "-Dc_args=-O2"),
                            self.key("-Dc_args=-O2", "-Dc_args=-O0"))

    def test_environment_changes(self):
        args = ["-Db_lto=true"]
        self.assertNotEqual(cache.application_key("old", args),
                            cache.application_key("new", args))


if __name__ == "__main__":
    unittest.main()
