#!/usr/bin/env python3
"""Fingerprint native build inputs without deleting or changing shared caches."""
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import shlex
import subprocess
import sys


def identity(path):
    path = Path(path)
    resolved = path.resolve()
    try:
        st = resolved.stat()
        return [str(resolved), st.st_size, st.st_mtime_ns]
    except FileNotFoundError:
        return [str(resolved), None, None]


def command_output(*args):
    try:
        return subprocess.check_output(args, stderr=subprocess.DEVNULL, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def cache_key(args=()):
    names = (
        "PATH", "PKG_CONFIG_PATH", "PKG_CONFIG_LIBDIR", "PKG_CONFIG_SYSROOT_DIR",
        "CMAKE_PREFIX_PATH", "CMAKE_TOOLCHAIN_FILE", "SDKROOT", "DEVELOPER_DIR",
        "MACOSX_DEPLOYMENT_TARGET", "CC", "CXX", "OBJC", "OBJCXX", "AR", "LD",
        "CFLAGS", "CXXFLAGS", "OBJCFLAGS", "OBJCXXFLAGS", "CPPFLAGS", "LDFLAGS",
        "CPATH", "LIBRARY_PATH", "C_INCLUDE_PATH", "CPLUS_INCLUDE_PATH",
        "EPHY_HOMEBREW_PREFIX",
    )
    env = {name: os.environ.get(name) for name in names}
    tools = {}
    for name in ("python3", "cc", "c++", "clang", "clang++", "gcc", "ninja", "cmake", "pkg-config"):
        path = shutil.which(name)
        if path:
            tools[name] = identity(path)

    # Include explicitly selected compiler executables and wrappers.
    for variable in ("CC", "CXX", "OBJC", "OBJCXX"):
        command = env[variable]
        if command:
            try:
                words = shlex.split(command)
            except ValueError:
                continue
            for word in words:
                if word.startswith("-"):
                    continue
                path = shutil.which(word)
                if path:
                    tools[variable + ":" + word] = identity(path)

    native_files = {}
    for arg in args:
        if arg.startswith("--native-file="):
            path = Path(arg.split("=", 1)[1])
            if path.is_file():
                native_files[str(path.resolve())] = hashlib.sha256(path.read_bytes()).hexdigest()

    prefix = env["EPHY_HOMEBREW_PREFIX"]
    kegs = {}
    if prefix:
        # opt links change when a formula is upgraded, removed, or relinked.
        for formula in sorted(set(os.environ.get("EPHY_HOMEBREW_FORMULAE", "").split())):
            kegs[formula] = identity(Path(prefix) / "opt" / formula)

    # Include actual pkg-config metadata, not just stable opt symlink spelling.
    dirs = []
    for value in (env["PKG_CONFIG_PATH"], env["PKG_CONFIG_LIBDIR"],
                  command_output("pkg-config", "--variable=pc_path", "pkg-config")):
        if value:
            dirs.extend(p for p in value.split(os.pathsep) if p)
    metadata = {}
    for directory in dict.fromkeys(dirs):
        p = Path(directory)
        files = []
        if p.is_dir():
            for pc in sorted(p.glob("*.pc")):
                if pc.is_file():
                    files.append([pc.name, identity(pc), hashlib.sha256(pc.read_bytes()).hexdigest()])
        metadata[directory] = [identity(p), files]

    sdk = None
    if platform.system() == "Darwin":
        sdk_path = env["SDKROOT"] or command_output("xcrun", "--show-sdk-path")
        if sdk_path:
            sdk = [identity(sdk_path), command_output("xcrun", "--show-sdk-version")]

    data = [2, platform.system(), platform.machine(), sys.version, env, tools, kegs, metadata, sdk, native_files]
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


if __name__ == "__main__":
    print(cache_key(sys.argv[1:]))
