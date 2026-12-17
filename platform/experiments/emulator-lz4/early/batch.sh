#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -eu
umask 077
here=$(dirname "$(realpath "$0")")
out=$(realpath -m "$1")
mode=$2
shift 2
[[ "$out/" != "$(realpath "$here/../../../..")/"* && $# -gt 0 ]]
mkdir "$out"
n=0
for label in "$@";do
    [[ "$label" =~ ^[a-z0-9-]+$ ]]
    n=$((n+1))
    path=$(printf '%s/%02d-%s' "$out" "$n" "$label")
    echo "$(date -u +%FT%TZ) $label"
    python3 -B "$here/early.py" "$label" "$mode" >"$path.json" 2>"$path.log"
done
