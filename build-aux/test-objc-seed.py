#!/usr/bin/env python3
"""Offline regression tests for Objective-C compiler discovery."""
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SEED = Path(__file__).with_name("cc-seed.py")
SPEC = importlib.util.spec_from_file_location("compiler_seed", SEED)
seed = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(seed)


class ObjcSeedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = os.environ.copy()
        for key in ("CC", "CXX", "OBJC", "OBJCXX", "CPPFLAGS", "CFLAGS",
                    "CXXFLAGS", "OBJCFLAGS", "OBJCXXFLAGS", "LDFLAGS",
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

    def test_explicit_objc_precedes_other_languages(self):
        self.env.update(OBJC="custom-clang", CC="other-clang",
                        CXX="clang++", OBJCXX="other-clang++")
        with patch.dict(os.environ, self.env, clear=True):
            self.assertEqual(list(seed.candidates("objc")),
                             [(["custom-clang"], "custom-clang")])

    def test_cc_candidate_requires_objc_probe(self):
        driver = self.compiler("clang", "assert any(a.endswith('.m') for a in sys.argv)\n"
                               "assert not any(a.endswith('.mm') for a in sys.argv)\n"
                               "assert '-framework' in sys.argv and 'Foundation' in sys.argv\n"
                               "assert '-DOBJC_TEST' in sys.argv\n"
                               "assert '-DCPP_TEST' in sys.argv\n"
                               "assert '-DC_ONLY' not in sys.argv\n"
                               "assert '-DCXX_ONLY' not in sys.argv\n"
                               "assert '-DOBJCXX_ONLY' not in sys.argv")
        self.env.update(CC=str(driver), OBJCFLAGS="-DOBJC_TEST",
                        CPPFLAGS="-DCPP_TEST", CFLAGS="-DC_ONLY",
                        CXXFLAGS="-DCXX_ONLY", OBJCXXFLAGS="-DOBJCXX_ONLY")
        with patch.dict(os.environ, self.env, clear=True):
            words, display = next(seed.candidates("objc"))
            self.assertEqual(display, str(driver))
            ok, detail = seed.probe(words, self.root, "objc")
            self.assertTrue(ok, detail)
            source = (self.root / "seed.m").read_text()
            self.assertIn("defined(__cplusplus)", source)
            self.assertIn("Foundation/Foundation.h", source)

    def test_explicit_failure_does_not_fallback(self):
        self.env["OBJC"] = str(self.compiler("bad", "raise SystemExit(1)"))
        self.env["CC"] = str(self.compiler("clang"))
        with patch.dict(os.environ, self.env, clear=True), \
             patch.object(seed.platform, "system", return_value="Darwin"), \
             patch.object(sys, "argv", [str(SEED), "--objc"]):
            self.assertEqual(seed.main(), 1)

    def test_non_darwin_refused(self):
        with patch.object(seed.platform, "system", return_value="Linux"), \
             patch.object(sys, "argv", [str(SEED), "--objc"]):
            self.assertEqual(seed.main(), 1)

    def test_shell_rejects_extra_arguments(self):
        shell = shutil.which("sh", path=os.defpath)
        result = subprocess.run([shell, str(SEED.with_name("objc.sh")), "--bad"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
