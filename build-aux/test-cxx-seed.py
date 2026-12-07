#!/usr/bin/env python3
"""Offline regression tests for the C++/Objective-C++ compiler seed."""
import importlib.util
import os
from pathlib import Path
import subprocess
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

SEED = Path(__file__).with_name("cc-seed.py")
SPEC = importlib.util.spec_from_file_location("compiler_seed", SEED)
seed = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(seed)


class CxxSeedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = os.environ.copy()
        for key in ("CC", "CXX", "OBJCXX", "CPPFLAGS", "CFLAGS", "CXXFLAGS",
                    "OBJCXXFLAGS", "LDFLAGS", "EPHY_HOMEBREW_PREFIX"):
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
        return subprocess.run([sys.executable, str(SEED), "--cxx"],
                              env=self.env, capture_output=True, text=True)

    def test_matching_versioned_driver(self):
        self.env["CC"] = str(self.root / "clang-24")
        expected = self.compiler("clang++-24")
        self.compiler("c++")
        result = self.run_seed()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(expected))

    def test_explicit_wrapper_and_cxxflags(self):
        wrapper = self.compiler("wrapper", "assert sys.argv[1] == 'clang++'\n"
                                "assert '-DCPP_TEST' in sys.argv\n"
                                "assert any(a.endswith('.cpp') for a in sys.argv)\n"
                                "assert '-DC_ONLY' not in sys.argv")
        self.env["CXX"] = str(wrapper) + " clang++"
        self.env["CXXFLAGS"] = "-DCPP_TEST"
        self.env["CFLAGS"] = "-DC_ONLY"
        result = self.run_seed()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), self.env["CXX"])

    def test_explicit_failure(self):
        self.env["CXX"] = str(self.compiler("bad", "raise SystemExit(1)"))
        self.compiler("c++")
        result = self.run_seed()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Explicit CXX failed", result.stderr)

    def test_objcpp_reuses_only_probed_cxx(self):
        driver = self.compiler("clang++", "assert '-framework' in sys.argv\n"
                               "assert 'Foundation' in sys.argv\n"
                               "assert '-DOBJCPP' in sys.argv\n"
                               "assert any(a.endswith('.mm') for a in sys.argv)")
        self.env["CXX"] = str(driver)
        self.env["OBJCXXFLAGS"] = "-DOBJCPP"
        with patch.dict(os.environ, self.env, clear=True):
            words, display = next(seed.candidates("objcxx"))
            self.assertEqual(display, str(driver))
            ok, detail = seed.probe(words, self.root, "objcxx")
            self.assertTrue(ok, detail)

    def test_shell_entry_points(self):
        # Exercise the real shell launchers without needing Apple frameworks.
        python = self.compiler("python3",
                               "assert sys.argv[1].endswith('cc-seed.py')\n"
                               "print(sys.argv[2])\n"
                               "raise SystemExit(0)")
        env = self.env.copy()
        env["PATH"] = str(python.parent) + os.pathsep + os.defpath
        shell = shutil.which("sh", path=os.defpath)
        cases = (("cxx.sh", (), "--cxx"),
                 ("objc.sh", (), "--objc"),
                 ("objcxx.sh", (), "--objcxx"),
                 ("cxx.sh", ("--objcxx",), "--objcxx"))
        for script, args, expected in cases:
            with self.subTest(script=script, args=args):
                result = subprocess.run(
                    [shell, str(SEED.with_name(script)), *args],
                    env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip(), expected)

    def test_objcpp_seed_rejects_extra_arguments(self):
        shell = shutil.which("sh", path=os.defpath)
        result = subprocess.run(
            [shell, str(SEED.with_name("objcxx.sh")), "--invalid"],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)

    def test_explicit_objcpp_has_precedence(self):
        self.env["OBJCXX"] = "custom-clang++"
        self.env["CXX"] = "other-clang++"
        with patch.dict(os.environ, self.env, clear=True):
            self.assertEqual(list(seed.candidates("objcxx")),
                             [(["custom-clang++"], "custom-clang++")])


if __name__ == "__main__":
    unittest.main()
