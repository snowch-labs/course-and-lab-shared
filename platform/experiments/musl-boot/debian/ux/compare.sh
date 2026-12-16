#!/bin/bash
# Run paired trials on separate origins with fresh Chromium processes.
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
out=$(realpath -m "$3")
mkdir -m700 "$out"
python3 serve.py 8521 "$1" >"$out/dash.http" 2>&1 & a=$!
python3 serve.py 8522 "$2" >"$out/bash.http" 2>&1 & b=$!
trap 'kill "$a" "$b" 2>/dev/null || true' EXIT
sleep 1
kill -0 "$a" "$b"
failure=0
for n in 1 2 3 4 5; do
    node bench.cjs http://127.0.0.1:8521/ c-dev pair >"$out/dash-$n.jsonl" & left=$!
    node bench.cjs http://127.0.0.1:8522/ c-dev pair >"$out/bash-$n.jsonl" & right=$!
    wait "$left" || failure=1
    wait "$right" || failure=1
    cat "$out/dash-$n.jsonl" "$out/bash-$n.jsonl"
done
exit "$failure"
