#!/bin/bash
# SPDX-License-Identifier: MIT
# Serial only. Keep every failure and refuse to pool an incomplete series.
set -eu
umask 077
here=$(dirname "$(realpath "$0")")
site=$(realpath "$1")
out=$(realpath -m "$2")
case "$out/" in "$(realpath "$here/../../..")/"*) exit 1;; esac
mkdir "$out"
failed=0
while IFS=, read -r id name profile other; do
    if [ "$id" = id ];then continue;fi
    printf '%s %s %s\n' "$id" "$name" "$profile"
    if python3 -B "$here/bench.py" "$site" "$name" "$profile" \
        > "$out/$id.partial" 2> "$out/$id.log"; then
        mv "$out/$id.partial" "$out/$id.json"
    else
        failed=1
        echo "Inspect $id"
    fi
done < "$here/results.csv"
test "$failed" -eq 0
python3 -B "$here/report.py" "$out" > "$out/replay.csv"
python3 -B "$here/plan.py" "$out/14.json" > "$out/observed.json"
diff -u "$here/plan.json" "$out/observed.json" || echo 'Inspect working set variance. Measurements use the original plan.'
