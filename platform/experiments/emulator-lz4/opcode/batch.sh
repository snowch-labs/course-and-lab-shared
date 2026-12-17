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
failed=0
for trial in "$@"; do
    [[ $trial =~ ^([0-9]+)-(ram|cpu|demand|accept)$ ]]
    n=${BASH_REMATCH[1]}
    mode=${BASH_REMATCH[2]}
    i=$((i+1))
    p=$(printf '%s/%02d-%s' "$out" "$i" "$trial")
    echo "$(date -u +%FT%TZ) $trial"
    if ! python3 -B "$here/trial.py" "$n" "$mode" >"$p.json" 2>"$p.log"; then
        echo "Failed $trial" >&2
        failed=1
    fi
done
exit "$failed"
