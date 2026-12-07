#!/usr/bin/env python3
"""Discover a native C compiler without installing tools or running target code."""
import os
from pathlib import Path
import platform
import shlex
import shutil
import subprocess
import sys
import tempfile


def candidates():
    explicit = os.environ.get("CC")
    if explicit:
        words = shlex.split(explicit)
        if not words:
            raise ValueError("CC does not contain a compiler command")
        yield words, explicit
        return

    names = ["cc"]
    if platform.system() == "Darwin" and shutil.which("xcrun"):
        try:
            clang = subprocess.check_output(
                ["xcrun", "--find", "clang"], text=True,
                stderr=subprocess.DEVNULL, timeout=15).strip()
            if clang:
                names.append(clang)
        except (OSError, subprocess.SubprocessError):
            pass
    names.extend(("clang", "gcc"))
    # Homebrew's GCC may be versioned without an unversioned gcc executable.
    prefix = os.environ.get("EPHY_HOMEBREW_PREFIX")
    if prefix:
        names.extend(str(path) for path in sorted(
            (Path(prefix) / "opt" / "gcc" / "bin").glob("gcc-*"),
            key=lambda path: int(path.name[4:]) if path.name[4:].isdigit() else -1,
            reverse=True) if path.name[4:].isdigit())
    seen = set()
    for name in names:
        path = shutil.which(name)
        if path and path not in seen:
            seen.add(path)
            yield [path], shlex.quote(path)


def probe(words, directory):
    source = directory / "seed.c"
    output = directory / "seed"
    source.write_text("#include <stddef.h>\nint main(void) { return 0; }\n",
                      encoding="utf-8")
    flags = []
    for variable in ("CPPFLAGS", "CFLAGS"):
        flags.extend(shlex.split(os.environ.get(variable, "")))
    link_flags = shlex.split(os.environ.get("LDFLAGS", ""))
    try:
        result = subprocess.run(
            [*words, *flags, str(source), *link_flags, "-o", str(output)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, errors="replace", timeout=60, check=False)
    except (OSError, subprocess.SubprocessError) as error:
        return False, str(error)
    if result.returncode != 0:
        return False, (result.stderr or result.stdout).strip()
    if not output.is_file() or not os.access(output, os.X_OK):
        return False, "compiler returned success without producing an executable"
    return True, ""


def main():
    if len(sys.argv) != 1:
        print("Usage: cc.sh (set CC to override)", file=sys.stderr)
        return 2
    try:
        with tempfile.TemporaryDirectory(prefix="ephy-cc-") as tmp:
            directory = Path(tmp)
            for words, display in candidates():
                # Do not allow an output left by a failed candidate to pass.
                (directory / "seed").unlink(missing_ok=True)
                ok, detail = probe(words, directory)
                if ok:
                    print(display)
                    return 0
                print(f"C compiler candidate {display} failed: {detail}",
                      file=sys.stderr)
    except (OSError, ValueError) as error:
        print(f"C compiler seed: {error}", file=sys.stderr)
        return 1
    if os.environ.get("CC"):
        print("Explicit CC failed; refusing to substitute a different compiler.",
              file=sys.stderr)
    else:
        print("No working C compiler found. Install a native toolchain or set CC.",
              file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
