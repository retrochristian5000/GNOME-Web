#!/bin/sh
# Discover a native C++ (or Darwin Objective-C++) compiler.
set -eu
root=$(CDPATH= cd -P "$(dirname "$0")" && pwd -P)
case "${1:-}" in
    '') [ "$#" -eq 0 ] || exit 2
        exec python3 "$root/cc-seed.py" --cxx ;;
    --objcxx) [ "$#" -eq 1 ] || exit 2
        exec python3 "$root/cc-seed.py" --objcxx ;;
    *) printf '%s\n' 'Usage: cxx.sh [--objcxx]' >&2; exit 2 ;;
esac
