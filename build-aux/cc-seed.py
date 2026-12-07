#!/usr/bin/env python3
"""Discover native C-family compilers without installing tools or running target code."""
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tempfile


MODES = {
    "c": ("CC", "C", "seed.c", ("CPPFLAGS", "CFLAGS")),
    "clang": ("CLANG", "Clang", "seed.c", ("CPPFLAGS", "CFLAGS")),
    "cxx": ("CXX", "C++", "seed.cpp", ("CPPFLAGS", "CXXFLAGS")),
    "objc": ("OBJC", "Objective-C", "seed.m", ("CPPFLAGS", "OBJCFLAGS")),
    "objcxx": ("OBJCXX", "Objective-C++", "seed.mm", ("CPPFLAGS", "OBJCXXFLAGS")),
}

CLANG_SOURCE = """#if !defined(__clang__) || !defined(__clang_major__)
#error Expected the Clang compiler frontend
#endif
#if defined(__cplusplus) || defined(__OBJC__)
#error Expected Clang in C mode
#endif
#include <stddef.h>
int main(void) { return 0; }
"""

CXX_SOURCE = """#ifndef __cplusplus
#error Expected a C++ frontend
#endif
#include <iostream>
#include <string>
int main() {
    std::string value("C++ seed");
    std::cout << value;
    return 0;
}
"""

OBJC_SOURCE = """#if !defined(__OBJC__) || defined(__cplusplus)
#error Expected an Objective-C frontend, not Objective-C++
#endif
#import <Foundation/Foundation.h>
int main(void) {
    @autoreleasepool {
        NSString *text = [NSString stringWithUTF8String:"Objective-C seed"];
        return text == nil;
    }
}
"""

OBJCXX_SOURCE = """#if !defined(__cplusplus) || !defined(__OBJC__)
#error Expected an Objective-C++ frontend
#endif
#import <Foundation/Foundation.h>
#include <string>
int main() {
    @autoreleasepool {
        std::string value("Objective-C++ seed");
        NSString *text = [NSString stringWithUTF8String:value.c_str()];
        return text == nil;
    }
}
"""


def paired_cxx():
    """Prefer the sibling driver of a directly selected C compiler."""
    words = shlex.split(os.environ.get("CC", ""))
    if len(words) != 1:
        return None
    path = Path(words[0])
    match = re.fullmatch(r"(clang|gcc|cc)(-\d+(?:\.\d+)*)?", path.name)
    if not match:
        return None
    family, suffix = match.groups()
    sibling = {"clang": "clang++", "gcc": "g++", "cc": "c++"}[family]
    return str(path.with_name(sibling + (suffix or "")))


def versioned_clang_names():
    """Search PATH order, with numeric version order within each directory."""
    for directory in os.get_exec_path():
        paths = []
        for path in Path(directory or ".").glob("clang-*"):
            match = re.fullmatch(r"clang-(\d+(?:\.\d+)*)", path.name)
            if match and path.is_file() and os.access(path, os.X_OK):
                version = tuple(map(int, match.group(1).split(".")))
                paths.append((version, path.name, str(path.absolute())))
        for _, _, path in sorted(paths, reverse=True):
            yield path


def candidates(mode="c"):
    variable, _, _, _ = MODES[mode]
    explicit = os.environ.get(variable)
    if explicit:
        words = shlex.split(explicit)
        if not words:
            raise ValueError(f"{variable} does not contain a compiler command")
        yield words, explicit
        return

    cxx = mode in ("cxx", "objcxx")
    seen = set()
    sibling_variable = {"objc": "CC", "objcxx": "CXX"}.get(mode)
    if sibling_variable and os.environ.get(sibling_variable):
        # A sibling driver is only a candidate; prove the actual .m/.mm frontend.
        display = os.environ[sibling_variable]
        words = shlex.split(display)
        if words:
            seen.add(tuple(words))
            yield words, display
    names = []
    if cxx:
        paired = paired_cxx()
        if paired:
            names.append(paired)
    clang_only = mode == "clang"
    names.append("clang" if clang_only else "c++" if cxx else "cc")
    if platform.system() == "Darwin" and shutil.which("xcrun"):
        try:
            clang = subprocess.check_output(
                ["xcrun", "--find", "clang++" if cxx else "clang"], text=True,
                stderr=subprocess.DEVNULL, timeout=15).strip()
            if clang:
                names.append(clang)
        except (OSError, subprocess.SubprocessError):
            pass
    if not clang_only:
        names.extend(("clang++", "g++") if cxx else ("clang", "gcc"))
    prefix = os.environ.get("EPHY_HOMEBREW_PREFIX")
    if clang_only:
        if prefix:
            names.append(str(Path(prefix) / "opt" / "llvm" / "bin" / "clang"))
        names.extend(versioned_clang_names())
    # Homebrew's GCC may be versioned without an unversioned driver.
    if prefix and not clang_only:
        stem = "g++-" if cxx else "gcc-"
        names.extend(str(path) for path in sorted(
            (Path(prefix) / "opt" / "gcc" / "bin").glob(stem + "*"),
            key=lambda path: int(path.name[len(stem):]) if path.name[len(stem):].isdigit() else -1,
            reverse=True) if path.name[len(stem):].isdigit())
    for name in names:
        path = shutil.which(name)
        if path and (path,) not in seen:
            seen.add((path,))
            yield [path], shlex.quote(path)


def probe(words, directory, mode="c"):
    _, _, filename, flag_variables = MODES[mode]
    source = directory / filename
    output = directory / "seed"
    sources = {"c": "#include <stddef.h>\nint main(void) { return 0; }\n",
               "clang": CLANG_SOURCE, "cxx": CXX_SOURCE,
               "objc": OBJC_SOURCE, "objcxx": OBJCXX_SOURCE}
    source.write_text(sources[mode], encoding="utf-8")
    flags = []
    for variable in flag_variables:
        flags.extend(shlex.split(os.environ.get(variable, "")))
    link_flags = shlex.split(os.environ.get("LDFLAGS", ""))
    if mode in ("objc", "objcxx"):
        link_flags.extend(("-framework", "Foundation"))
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
    modes = {"--clang": "clang", "--cxx": "cxx", "--objc": "objc", "--objcxx": "objcxx"}
    mode = modes.get(sys.argv[1], "") if len(sys.argv) == 2 else "c" if len(sys.argv) == 1 else ""
    if not mode:
        print("Usage: cc-seed.py [--clang|--cxx|--objc|--objcxx]", file=sys.stderr)
        return 2
    variable, label, _, _ = MODES[mode]
    if mode in ("objc", "objcxx") and platform.system() != "Darwin":
        print(f"{label} Foundation seed requires Darwin.", file=sys.stderr)
        return 1
    try:
        with tempfile.TemporaryDirectory(prefix="ephy-" + mode + "-") as tmp:
            directory = Path(tmp)
            for words, display in candidates(mode):
                # Do not allow an output left by a failed candidate to pass.
                (directory / "seed").unlink(missing_ok=True)
                ok, detail = probe(words, directory, mode)
                if ok:
                    print(display)
                    return 0
                print(f"{label} compiler candidate {display} failed: {detail}",
                      file=sys.stderr)
    except (OSError, ValueError) as error:
        print(f"{label} compiler seed: {error}", file=sys.stderr)
        return 1
    if os.environ.get(variable):
        print(f"Explicit {variable} failed; refusing to substitute a different compiler.",
              file=sys.stderr)
    else:
        print(f"No working {label} compiler found. Install a native toolchain or set {variable}.",
              file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
