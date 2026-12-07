#!/usr/bin/env python3
"""Offline tests for the C compiler seed using controlled compiler doubles."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SEED = Path(__file__).with_name("cc-seed.py")


class SeedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = os.environ.copy()
        for key in ("CC", "CPPFLAGS", "CFLAGS", "LDFLAGS", "EPHY_HOMEBREW_PREFIX"):
            self.env.pop(key, None)
        self.env["PATH"] = str(self.root)

    def compiler(self, name, body):
        path = self.root / name
        path.write_text("#!" + sys.executable + "\n" + body, encoding="utf-8")
        path.chmod(0o755)
        return path

    def run_seed(self):
        return subprocess.run([sys.executable, str(SEED)], env=self.env,
                              capture_output=True, text=True)

    def test_fallback_after_broken_cc(self):
        self.compiler("cc", "raise SystemExit(1)\n")
        good = self.compiler("clang", "import sys\nopen(sys.argv[-1], 'w').close()\nimport os\nos.chmod(sys.argv[-1], 0o755)\n")
        result = self.run_seed()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(good))

    def test_explicit_failure_is_not_replaced(self):
        self.env["CC"] = str(self.compiler("broken", "raise SystemExit(1)\n"))
        self.compiler("cc", "import sys\nopen(sys.argv[-1], 'w').close()\nimport os\nos.chmod(sys.argv[-1], 0o755)\n")
        result = self.run_seed()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Explicit CC failed", result.stderr)

    def test_wrapper_and_flags_preserved(self):
        wrapper = self.compiler("wrapper", "import sys\nassert sys.argv[1] == 'clang'\nassert '-DTEST' in sys.argv\nopen(sys.argv[-1], 'w').close()\nimport os\nos.chmod(sys.argv[-1], 0o755)\n")
        self.env["CC"] = str(wrapper) + " clang"
        self.env["CFLAGS"] = "-DTEST"
        result = self.run_seed()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), self.env["CC"])

    def test_no_output_rejected(self):
        self.compiler("cc", "raise SystemExit(0)\n")
        self.assertNotEqual(self.run_seed().returncode, 0)


if __name__ == "__main__":
    unittest.main()
