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
        "OBJC_INCLUDE_PATH", "COMPILER_PATH", "GCC_EXEC_PREFIX",
        "CC_LD", "CXX_LD", "OBJC_LD", "OBJCXX_LD", "CPP_LD", "OBJCPP_LD",
        "PKG_CONFIG", "CMAKE_GENERATOR", "CMAKE_GENERATOR_PLATFORM",
        "CMAKE_GENERATOR_TOOLSET", "CMAKE_OSX_ARCHITECTURES", "CMAKE_OSX_SYSROOT",
        "CMAKE_OSX_DEPLOYMENT_TARGET",
        "EPHY_HOMEBREW_PREFIX",
    )
    env = {name: os.environ.get(name) for name in names}
    tools = {}
    for name in ("python3", "cc", "c++", "clang", "clang++", "gcc", "ninja", "cmake", "pkg-config"):
        path = shutil.which(name)
        if path:
            tools[name] = identity(path)

    # Include explicitly selected compiler executables and wrappers.
    for variable in ("CC", "CXX", "OBJC", "OBJCXX", "AR", "LD",
                     "CC_LD", "CXX_LD", "OBJC_LD", "OBJCXX_LD", "CPP_LD", "OBJCPP_LD",
                     "PKG_CONFIG"):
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

    # Use the same pkg-config command as the build, including wrapper arguments.
    pkg_config = env["PKG_CONFIG"] or "pkg-config"
    if Path(pkg_config).is_file():
        pkg_config_command = [pkg_config]
    else:
        pkg_config_command = shlex.split(pkg_config)
    if not pkg_config_command:
        raise ValueError("PKG_CONFIG must specify a command")

    # Include actual pkg-config metadata, not just stable opt symlink spelling.
    dirs = []
    for value in (env["PKG_CONFIG_PATH"], env["PKG_CONFIG_LIBDIR"],
                  command_output(*pkg_config_command, "--variable=pc_path", "pkg-config")):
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

    toolchain = env["CMAKE_TOOLCHAIN_FILE"]
    toolchain_file = None
    if toolchain and Path(toolchain).is_file():
        toolchain_file = hashlib.sha256(Path(toolchain).read_bytes()).hexdigest()

    data = [4, platform.system(), platform.machine(), sys.version, env, tools,
            kegs, metadata, sdk, native_files, toolchain_file]
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def application_key(environment_key, args):
    # Preserve order and duplicates: later arguments can override earlier
    # arguments, and order inside compiler/linker flag lists is significant.
    data = ["application-v1", environment_key, list(args)]
    return hashlib.sha256(json.dumps(data, ensure_ascii=True).encode()).hexdigest()


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--application":
        print(application_key(sys.argv[2], sys.argv[3:]))
    else:
        print(cache_key(sys.argv[1:]))
