#!/bin/sh
# Configure and build GNOME Web without modifying dependency pins.
set -eu

fail() {
    printf 'Error: %s\n' "$*" >&2
    exit 1
}

usage() {
    cat <<'USAGE'
Usage: ./build.sh [--webkit-fork] [--jobs N] [--test] [-- MESON_OPTIONS...]

  --webkit-fork  Initialize and build the pinned WebKitGTK submodule.
  --jobs N       Limit parallel build jobs (default: 2).
  --test         Run GNOME Web tests after compilation.
  --help         Show this help.

By default, use installed WebKitGTK. This script is for native builds only.
Build products stay under _build; no system packages or browser are installed.
USAGE
}

provider=system
jobs=2
run_tests=no
while [ "$#" -gt 0 ]; do
    case "$1" in
        --webkit-fork) provider=fork; shift ;;
        --jobs)
            [ "$#" -ge 2 ] || fail '--jobs requires a positive integer.'
            jobs=$2
            shift 2 ;;
        --test) run_tests=yes; shift ;;
        --help|-h) usage; exit 0 ;;
        --) shift; break ;;
        *) fail "Unknown argument: $1 (see --help)." ;;
    esac
done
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

root=$(CDPATH= cd -P "$(dirname "$0")" && pwd -P)
cd "$root"
[ -f meson.build ] || fail 'GNOME Web source directory not found.'

run() {
    sh "$root/build-aux/homebrew-env.sh" "$@"
}

require_tools() {
    run sh -c 'for tool do
        command -v "$tool" >/dev/null 2>&1 || {
            printf "Error: Required build tool not found: %s\n" "$tool" >&2
            exit 1
        }
    done' sh "$@"
}

require_tools meson ninja pkg-config
webkit_prefix=
app_build="$root/_build/system"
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

    webkit_build="$root/_build/webkit/$pin/build"
    webkit_prefix="$root/_build/webkit/$pin/install"
    app_build="$root/_build/webkit-fork-$pin"
    printf 'Building WebKitGTK at %s\n' "$pin"
    run cmake -S "$root/$module" -B "$webkit_build" -G Ninja \
        -DPORT=GTK -DUSE_GTK4=ON -DCMAKE_BUILD_TYPE=RelWithDebInfo \
        -DCMAKE_INSTALL_PREFIX="$webkit_prefix" -DCMAKE_INSTALL_LIBDIR=lib
    run cmake --build "$webkit_build" --parallel "$jobs"
    run cmake --install "$webkit_build"
    PKG_CONFIG_PATH="$webkit_prefix/lib/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
    export PKG_CONFIG_PATH
fi

printf 'Configuring GNOME Web (%s WebKitGTK).\n' "$provider"
if [ -f "$app_build/meson-private/coredata.dat" ]; then
    run meson setup --reconfigure "$app_build" "$root" "$@" \
        "-Dwebkit-fork-prefix=$webkit_prefix"
else
    run meson setup "$app_build" "$root" "$@" \
        "-Dwebkit-fork-prefix=$webkit_prefix"
fi
run meson compile -C "$app_build" -j "$jobs"
if [ "$run_tests" = yes ]; then
    run meson test -C "$app_build" --num-processes "$jobs" --print-errorlogs
fi
printf 'GNOME Web build completed: %s\n' "$app_build"
