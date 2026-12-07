#!/usr/bin/env python3
"""Offline regression tests for the Clang compiler-family seed."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SEED = Path(__file__).with_name("cc-seed.py")
SPEC = importlib.util.spec_from_file_location("compiler_seed", SEED)
seed = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(seed)


class ClangSeedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = os.environ.copy()
        for key in ("CLANG", "CC", "CPPFLAGS", "CFLAGS", "LDFLAGS",
                    "EPHY_HOMEBREW_PREFIX"):
            self.env.pop(key, None)
        self.env["PATH"] = str(self.root)

    def compiler(self, name, checks=""):
        path = self.root / name
        path.write_text("#!" + sys.executable + "\nimport sys, os\n" +
                        checks + "\nopen(sys.argv[-1], 'w').close()\n"
                        "os.chmod(sys.argv[-1], 0o755)\n", encoding="utf-8")
        path.chmod(0o755)
        return path

    def run_seed(self):
        return subprocess.run([sys.executable, str(SEED), "--clang"],
                              env=self.env, capture_output=True, text=True)

    def test_version_order_and_exclude_other_tools(self):
        self.compiler("clang-9")
        preferred = self.compiler("clang-24")
        self.compiler("clang-format")
        self.compiler("gcc")
        with patch.dict(os.environ, self.env, clear=True), \
             patch.object(seed.platform, "system", return_value="Linux"):
            self.assertEqual(next(seed.candidates("clang"))[0], [str(preferred)])
            self.assertEqual(len(list(seed.candidates("clang"))), 2)

    def test_explicit_wrapper_and_flags(self):
        driver = self.compiler("wrapper", "assert sys.argv[1] == 'clang'\n"
                               "assert '-DTEST' in sys.argv\n"
                               "source = next(a for a in sys.argv if a.endswith('.c'))\n"
                               "assert '__clang__' in open(source).read()")
        self.env["CLANG"] = str(driver) + " clang"
        self.env["CFLAGS"] = "-DTEST"
        result = self.run_seed()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), self.env["CLANG"])

    def test_explicit_failure_does_not_fallback(self):
        self.env["CLANG"] = str(self.compiler("broken", "raise SystemExit(1)"))
        self.compiler("clang")
        result = self.run_seed()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Explicit CLANG failed", result.stderr)

    def test_gcc_is_not_a_candidate(self):
        self.compiler("gcc")
        self.compiler("cc")
        with patch.dict(os.environ, self.env, clear=True), \
             patch.object(seed.platform, "system", return_value="Linux"):
            self.assertEqual(list(seed.candidates("clang")), [])

    def test_compile_failure_falls_back_to_versioned_clang(self):
        self.compiler("clang", "raise SystemExit(1)")
        expected = self.compiler("clang-24")
        with patch.dict(os.environ, self.env, clear=True), \
             patch.object(seed.platform, "system", return_value="Linux"):
            candidates = list(seed.candidates("clang"))
            self.assertFalse(seed.probe(candidates[0][0], self.root, "clang")[0])
            self.assertEqual(candidates[1][0], [str(expected)])
            self.assertTrue(seed.probe(candidates[1][0], self.root, "clang")[0])


if __name__ == "__main__":
    unittest.main()
