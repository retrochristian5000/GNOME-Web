#!/bin/sh
# Discover a working Clang C frontend; stdout contains only the command.
set -eu
root=$(CDPATH= cd -P "$(dirname "$0")" && pwd -P)
if [ "$#" -ne 0 ]; then
    printf '%s\n' 'Usage: clang.sh (set CLANG to override)' >&2
    exit 2
fi
exec python3 "$root/cc-seed.py" --clang
