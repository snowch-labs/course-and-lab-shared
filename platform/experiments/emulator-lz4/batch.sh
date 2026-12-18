#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run one Chromium at a time. Keep partial results including any failed attempts.
set -eu
umask 077
here=$(dirname "$(realpath "$0")")
out=$(realpath -m "$1")
mode=$2
shift 2
repo=$(realpath "$here/../../..")
[[ "$out/" != "$repo/"* && $# -gt 0 ]]
[[ "$mode" =~ ^(screen|c-dev|lesson|extended)$ ]]
mkdir "$out"
i=0
for case in "$@"; do
    [[ "$case" =~ ^(stock|control|t[0-9]{2})$ ]]
    i=$((i + 1))
    file=$(printf '%s/%02d-%s' "$out" "$i" "$case")
    echo "$(date -u +%FT%TZ) $file"
    if ! python3 -B "$here/experiment.py" "$case" "$mode" >"$file.json" 2>"$file.log"; then
        echo "Failure at $file" >&2
        exit 1
    fi
    cat "$file.json"
done
