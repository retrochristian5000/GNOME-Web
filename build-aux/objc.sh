#!/bin/sh
# Discover a native Darwin Objective-C compiler; stdout contains only the command.
set -eu
root=$(CDPATH= cd -P "$(dirname "$0")" && pwd -P)
if [ "$#" -ne 0 ]; then
    printf '%s\n' 'Usage: objc.sh (set OBJC to override)' >&2
    exit 2
fi
exec python3 "$root/cc-seed.py" --objc
