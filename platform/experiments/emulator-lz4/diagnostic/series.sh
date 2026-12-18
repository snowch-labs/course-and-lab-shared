#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -eu
umask 077
here=$(dirname "$(realpath "$0")")
out=$(realpath -m "${OUT:?private output needed}")
[[ "$out/" != "$(realpath "$here/../../../..")/"* ]]
mkdir "$out"
run_trial() {
    echo "$(date -u +%FT%TZ) $1"
    python3 -B "$here/run.py" "${1%?}" >"$out/$1.json" 2>"$out/$1.log"
}
control() {
    bash "$here/../ceiling/batch.sh" "$out/control$1" ram-full-0
}
control 1
run_trial kernel1
# Separate pilot records for compatibility with the original study.
run_trial kernel2
run_trial cpu1
run_trial kernel3
control 2
OUT="$out/bin1" run_trial build1
OUT="$out/bin2" run_trial build2
export PROBE="$out/bin1"
python3 -B "$here/evidence.py" "$SITE" "$SOURCE_TAR" "$PROBE" "$out/bin2"
for test in cpu2 kernel4 cpu3 stages1 split1 linker1 calls1 cpu4 stages2; do
    run_trial "$test"
done
control 3
for test in symbols1 touch1 stages3 touch2; do
    run_trial "$test"
done
python3 -B "$here/diagnostic_stats.py" "$out" "$out"
