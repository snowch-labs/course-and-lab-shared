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
for name in "$@";do
    [[ "$name" =~ ^[a-z0-9-]+$ ]]
    n=$((n+1))
    path=$(printf '%s/%02d-%s' "$out" "$n" "$name")
    echo "$(date -u +%FT%TZ) $name"
    python3 -B "$here/study.py" "$name" "$mode" >"$path.json" 2>"$path.log"
done
