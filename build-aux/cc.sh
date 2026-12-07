#!/bin/sh
# Discover a working native C compiler; stdout contains only the command.
set -eu
root=$(CDPATH= cd -P "$(dirname "$0")" && pwd -P)
exec python3 "$root/cc-seed.py" "$@"
