#!/bin/sh
# Refresh a clean native checkout without advancing dependency pins.
set -eu

mode=$1
provider=$2
module=third-party/WebKit

skip() {
    if [ "$mode" = 1 ]; then
        printf 'Error: %s\n' "$*" >&2
        exit 1
    fi
    printf 'Warning: %s; continuing without source updates.\n' "$*" >&2
    exit 0
}

fail() {
    printf 'Error: %s\n' "$*" >&2
    exit 1
}

command -v git >/dev/null 2>&1 || skip 'Git is unavailable'
root=$(pwd -P)
toplevel=$(git rev-parse --show-toplevel 2>/dev/null) || skip 'Not a Git checkout'
[ "$toplevel" = "$root" ] || skip 'Not the GNOME Web Git root'
git symbolic-ref -q HEAD >/dev/null || skip 'GNOME Web HEAD is detached'
git rev-parse --verify '@{upstream}' >/dev/null 2>&1 || skip 'No configured upstream branch'
status=$(git status --porcelain --ignore-submodules=none --untracked-files=normal) || fail 'Cannot inspect GNOME Web working tree.'
[ -z "$status" ] || skip 'GNOME Web has local changes or a mismatched submodule'

# Preserve attached WebKit development branches, even when currently clean.
if [ -e "$module/.git" ] && git -C "$module" symbolic-ref -q HEAD >/dev/null; then
    skip 'WebKit is on a local branch; detach at the recorded pin manually to enable updates'
fi

before=$(git rev-parse --verify HEAD)
printf 'Checking GNOME Web upstream for updates.\n'
if ! git -c merge.autostash=false -c rebase.autoStash=false pull --ff-only --no-rebase --recurse-submodules=no; then
    after=$(git rev-parse --verify HEAD) || fail 'Cannot verify HEAD after failed pull.'
    [ "$before" = "$after" ] || fail 'Pull failed after changing HEAD; inspect the checkout.'
    status=$(git status --porcelain --ignore-submodules=none --untracked-files=normal) || fail 'Cannot inspect checkout after failed pull.'
    [ -z "$status" ] || fail 'Pull left local changes; inspect the checkout.'
    skip 'Fast-forward pull failed'
fi

# Keep the large optional WebKit checkout lazy for system-only builds.
if [ "$provider" = fork ] || [ -e "$module/.git" ]; then
    pin=$(git rev-parse --verify "HEAD:$module") || fail 'Cannot resolve WebKit pin after pull.'
    staged=$(git rev-parse --verify ":$module") || fail 'Cannot resolve staged WebKit pin after pull.'
    [ "$pin" = "$staged" ] || fail 'WebKit pin changed in the index during update.'
    if [ -e "$module/.git" ]; then
        status=$(git -C "$module" status --porcelain --ignore-submodules=none --untracked-files=normal) || fail 'Cannot inspect WebKit working tree.'
        [ -z "$status" ] || fail 'WebKit has local changes; refusing to update.'
        if git -C "$module" symbolic-ref -q HEAD >/dev/null; then
            fail 'WebKit is on a local branch; refusing to detach it.'
        fi
    fi
    git submodule sync --recursive -- "$module"
    git submodule update --init --checkout -- "$module"
    actual=$(git -C "$module" rev-parse --verify HEAD)
    [ "$actual" = "$pin" ] || fail 'WebKit checkout does not match the recorded pin.'
fi
