#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -eu
umask 077
here=$(dirname "$(realpath "$0")")
out=$(realpath -m "$1")
shift
[[ "$out/" != "$(realpath "$here/../../../..")/"* && $# -gt 0 ]]
mkdir "$out"
i=0
for spec in "$@";do
    [[ "$spec" =~ ^([a-z0-9]+)-(screen|full|double)-(0|290)$ ]]
    i=$((i+1))
    path=$(printf "%s/%02d-%s" "$out" "$i" "$spec")
    echo "$(date -u +%FT%TZ) $spec"
    python3 -B "$here/run.py" "${BASH_REMATCH[1]}" "${BASH_REMATCH[2]}" "${BASH_REMATCH[3]}" >"$path.json" 2>"$path.log"
    cat "$path.json"
done
