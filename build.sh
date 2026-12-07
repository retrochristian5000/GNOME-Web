#!/bin/sh
# Configure and build GNOME Web without modifying dependency pins.
set -eu

fail() {
    printf 'Error: %s\n' "$*" >&2
    exit 1
}

usage() {
    cat <<'USAGE'
Usage: ./build.sh [--webkit-fork|--system-webkit] [--update|--no-update]
                  [--jobs N] [--test|--no-test] [-- MESON_OPTIONS...]
       ./build.sh menuconfig

  menuconfig     Edit and save local build settings without building.
  --webkit-fork  Initialize and build the pinned WebKitGTK submodule.
  --system-webkit Use installed WebKitGTK instead of the fork.
  --jobs N       Limit parallel build jobs (default: 2).
  --test         Run GNOME Web tests after compilation.
  --no-test      Skip post-build tests.
  --update       Require a successful Git source update before building.
  --no-update    Skip Git source refresh (missing pinned submodules may still clone).
  --help         Show this help.

By default, use installed WebKitGTK and the pinned Meson fork (Python 3.10+).
This script is for native builds only.
Build products stay under _build; no system packages or browser are installed.
WHP_SOURCE_UPDATE=auto (default), 1 (required), or 0 (disabled).
USAGE
}

root=$(CDPATH= cd -P "$(dirname "$0")" && pwd -P)
cd "$root"
[ -f meson.build ] || fail 'GNOME Web source directory not found.'

# Resolve Homebrew once per build rather than once per Git/Meson/CMake command.
case "${1:-}" in
    --help|-h) usage; exit 0 ;;
esac
if [ "${EPHY_BUILD_ENV_READY:-}" != 1 ]; then
    exec sh "$root/build-aux/homebrew-env.sh" env EPHY_BUILD_ENV_READY=1 sh "$root/build.sh" "$@"
fi

run() {
    "$@"
}

# Menu configuration is available before Git refresh or dependency discovery.
case "${1:-}" in
    menuconfig|--menuconfig)
        [ "$#" -eq 1 ] || fail 'menuconfig takes no additional arguments.'
        run python3 "$root/build-aux/menuconfig.py" menu
        exit ;;
    --help|-h) usage; exit 0 ;;
esac

# Saved settings are data, not shell code. Explicit CLI arguments come last.
if [ "${EPHY_MENUCONFIG_APPLIED:-}" != 1 ] && [ -f "$root/_build/menuconfig.json" ]; then
    run python3 "$root/build-aux/menuconfig.py" build "$@"
    exit
fi

provider=system
jobs=2
run_tests=no
source_update=${WHP_SOURCE_UPDATE:-auto}
while [ "$#" -gt 0 ]; do
    case "$1" in
        --webkit-fork) provider=fork; shift ;;
        --system-webkit) provider=system; shift ;;
        --jobs)
            [ "$#" -ge 2 ] || fail '--jobs requires a positive integer.'
            jobs=$2
            shift 2 ;;
        --test) run_tests=yes; shift ;;
        --no-test) run_tests=no; shift ;;
        --update) source_update=1; shift ;;
        --no-update) source_update=0; shift ;;
        --help|-h) usage; exit 0 ;;
        --) shift; break ;;
        *) fail "Unknown argument: $1 (see --help)." ;;
    esac
done
case "$source_update" in
    auto|0|1) ;;
    *) fail 'WHP_SOURCE_UPDATE must be auto, 0 or 1.' ;;
esac
case "$jobs" in
    ''|*[!0-9]*) fail '--jobs requires a positive integer.' ;;
esac
case "$jobs" in
    *[1-9]*) ;;
    *) fail '--jobs must be greater than zero.' ;;
esac
for arg in "$@"; do
    case "$arg" in
        --cross-file|--cross-file=*) fail 'Use manual Meson configuration for cross builds.' ;;
        --wipe|--clearcache|--reconfigure|--help|-h|--version|--|-Dwebkit-fork-prefix*)
            fail "Build script controls this option: $arg." ;;
        -*) ;;
        *) fail "Pass Meson options using the --option=value or -Dname=value form: $arg." ;;
    esac
done

require_tools() {
    run sh -c 'for tool do
        command -v "$tool" >/dev/null 2>&1 || {
            printf "Error: Required build tool not found: %s\n" "$tool" >&2
            exit 1
        }
    done' sh "$@"
}

# Refresh before configuring tools or resolving the WebKit gitlink.
if [ "$source_update" != 0 ]; then
    before=$(run git rev-parse --verify HEAD 2>/dev/null || :)
    run sh "$root/build-aux/update-source.sh" "$source_update" "$provider"
    after=$(run git rev-parse --verify HEAD 2>/dev/null || :)
    if [ "$before" != "$after" ]; then
        printf 'Source updated; restarting with the refreshed build launcher.\n'
        set -- -- "$@"
        if [ "$run_tests" = yes ]; then
            set -- --test "$@"
        fi
        if [ "$provider" = fork ]; then
            set -- --webkit-fork "$@"
        fi
        exec sh "$root/build.sh" --no-update --jobs "$jobs" "$@"
    fi
fi

require_tools git python3 ninja
# An explicit pkg-config command may be a wrapper or an absolute path.
if [ -z "${PKG_CONFIG:-}" ]; then
    require_tools pkg-config
fi

# Native files may specify their own compiler; leave their selection to Meson.
seed_cc=yes
for arg in "$@"; do
    case "$arg" in
        --native-file=*) seed_cc=no ;;
    esac
done
if [ "$seed_cc" = yes ]; then
    # CLANG is an opt-in family selection; explicit CC still takes precedence.
    if [ -z "${CC:-}" ] && [ -n "${CLANG:-}" ]; then
        CC=$(run sh "$root/build-aux/clang.sh") || fail 'Clang compiler seed failed.'
    else
        CC=$(run sh "$root/build-aux/cc.sh") || fail 'C compiler seed failed.'
    fi
    export CC
    printf 'C compiler: %s\n' "$CC"
    # WebKit requires C++; the Darwin Objective-C++ backend is optional in auto mode.
    if [ "$provider" = fork ] || [ -n "${CXX:-}" ] || [ "$(uname -s)" = Darwin ]; then
        if selected_cxx=$(run sh "$root/build-aux/cxx.sh"); then
            CXX=$selected_cxx
            export CXX
            printf 'C++ compiler: %s\n' "$CXX"
        elif [ "$provider" = fork ] || [ -n "${CXX:-}" ]; then
            fail 'C++ compiler seed failed.'
        else
            printf 'Warning: optional C++ seed failed; continuing.\n' >&2
        fi
    fi
    # The Darwin desktop backend requires Objective-C even when ARC is off.
    if [ "$(uname -s)" = Darwin ]; then
        OBJC=$(run sh "$root/build-aux/objc.sh") || fail 'Objective-C compiler seed failed.'
        export OBJC
        printf 'Objective-C compiler: %s\n' "$OBJC"
    fi
    # Objective-C++ has its own environment and .mm compiler/linker probe.
    if [ "$(uname -s)" = Darwin ]; then
        if selected_objcpp=$(run sh "$root/build-aux/objcxx.sh"); then
            OBJCXX=$selected_objcpp
            export OBJCXX
            printf 'Objective-C++ compiler: %s\n' "$OBJCXX"
        elif [ -n "${OBJCXX:-}" ]; then
            fail 'Explicit Objective-C++ compiler seed failed.'
        else
            printf 'Warning: optional Objective-C++ seed failed; leaving selection to Meson.\n' >&2
        fi
    fi
else
    printf 'Compiler selection deferred to Meson native file.\n'
fi
meson_module=third-party/Meson
meson_pin=$(run git rev-parse --verify "HEAD:$meson_module") || fail 'Cannot resolve the Meson submodule pin.'
meson_staged=$(run git rev-parse --verify ":$meson_module") || fail 'Cannot resolve the staged Meson submodule pin.'
[ "$meson_pin" = "$meson_staged" ] || fail 'Meson submodule pin has staged changes.'
if [ ! -e "$meson_module/.git" ]; then
    printf 'Initializing pinned Meson submodule (network access may be required).\n'
    run git submodule update --init --checkout -- "$meson_module"
fi
[ -e "$meson_module/.git" ] && [ -f "$meson_module/meson.py" ] || fail 'Meson checkout is incomplete.'
meson_actual=$(run git -C "$meson_module" rev-parse --verify HEAD)
[ "$meson_actual" = "$meson_pin" ] || fail 'Meson checkout differs from the pinned commit.'
meson_dirty=$(run git -C "$meson_module" status --porcelain --untracked-files=normal)
[ -z "$meson_dirty" ] || fail 'Meson checkout has local changes; use a clean pinned checkout or build manually.'
meson_entry="$root/$meson_module/meson.py"
run_meson() {
    run python3 "$meson_entry" "$@"
}
meson_version=$(run_meson --version) || fail 'Pinned Meson requires a working Python 3.10+.'
printf 'Using pinned Meson %s (%s).\n' "$meson_version" "$meson_pin"

# Isolate incompatible dependency caches; never delete existing builds.
cache_key=$(run python3 "$root/build-aux/build-cache-key.py" "$@")
printf 'Build environment cache key: %s\n' "$cache_key"
app_cache_key=$(run python3 "$root/build-aux/build-cache-key.py" --application "$cache_key" "$@")
printf 'GNOME Web configuration cache key: %s\n' "$app_cache_key"
webkit_prefix=
app_build="$root/_build/system/meson-$meson_pin/$app_cache_key"
if [ "$provider" = fork ]; then
    require_tools git cmake
    module=third-party/WebKit
    pin=$(run git rev-parse --verify "HEAD:$module") || fail 'Cannot resolve the WebKit submodule pin.'
    staged=$(run git rev-parse --verify ":$module") || fail 'Cannot resolve the staged WebKit submodule pin.'
    [ "$staged" = "$pin" ] || fail 'WebKit submodule pin has staged changes; commit or review them before building.'
    if [ ! -e "$module/.git" ]; then
        printf 'Initializing pinned WebKit submodule (network access may be required).\n'
        run git submodule update --init --checkout -- "$module"
    fi
    [ -e "$module/.git" ] || fail 'WebKit submodule is not initialized.'
    [ -f "$module/CMakeLists.txt" ] || fail 'WebKit source checkout is incomplete.'
    actual=$(run git -C "$module" rev-parse --verify HEAD)
    [ "$actual" = "$pin" ] || fail 'WebKit checkout differs from the pinned commit; review it before updating the submodule.'
    dirty=$(run git -C "$module" status --porcelain --untracked-files=normal)
    [ -z "$dirty" ] ||
        fail 'WebKit checkout has local changes; use a clean pinned checkout or build it manually.'

    webkit_build="$root/_build/webkit/$pin/$cache_key/build"
    webkit_prefix="$root/_build/webkit/$pin/$cache_key/install"
    app_build="$root/_build/webkit-fork-$pin/meson-$meson_pin/$app_cache_key"
    printf 'Building WebKitGTK at %s\n' "$pin"
    # CMake initializes language flags from CFLAGS/CXXFLAGS/etc., not
    # CPPFLAGS. Apply shared preprocessor flags only to the CMake subprocess;
    # Meson already handles CPPFLAGS independently.
    run env CFLAGS="${CPPFLAGS:+$CPPFLAGS }${CFLAGS:-}" \
        CXXFLAGS="${CPPFLAGS:+$CPPFLAGS }${CXXFLAGS:-}" \
        OBJCFLAGS="${CPPFLAGS:+$CPPFLAGS }${OBJCFLAGS:-}" \
        OBJCXXFLAGS="${CPPFLAGS:+$CPPFLAGS }${OBJCXXFLAGS:-}" \
        cmake -S "$root/$module" -B "$webkit_build" -G Ninja \
        -DPORT=GTK -DUSE_GTK4=ON -DCMAKE_BUILD_TYPE=RelWithDebInfo \
        -DCMAKE_INSTALL_PREFIX="$webkit_prefix" -DCMAKE_INSTALL_LIBDIR=lib
    run cmake --build "$webkit_build" --parallel "$jobs"
    run cmake --install "$webkit_build"
    PKG_CONFIG_PATH="$webkit_prefix/lib/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
    export PKG_CONFIG_PATH
fi

printf 'Configuring GNOME Web (%s WebKitGTK).\n' "$provider"
if [ -f "$app_build/meson-private/coredata.dat" ]; then
    run_meson setup --reconfigure "$app_build" "$root" "$@" \
        "-Dwebkit-fork-prefix=$webkit_prefix"
else
    run_meson setup "$app_build" "$root" "$@" \
        "-Dwebkit-fork-prefix=$webkit_prefix"
fi
run_meson compile -C "$app_build" -j "$jobs"
if [ "$run_tests" = yes ]; then
    run_meson test -C "$app_build" --num-processes "$jobs" --print-errorlogs
fi
printf 'GNOME Web build completed: %s\n' "$app_build"
