#!/bin/bash
# Private loopback experiments. Run from the repository root on Linux.
set -eu
archive=${1:?supply the original rc.2 archive}
work=${2:?supply a new private path outside Git}
lab=perf/v64
umask 077
case "$(realpath -m "$work")/" in
  "$PWD/"*) echo "Use scratch storage outside the repository" >&2; exit 2 ;;
esac
mkdir "$work"
export NODE_PATH="$PWD/templates/minimal-lab/tests/node_modules"
export DONOR="$work/donor1.json"
export SITE=http://127.0.0.1:8422/course/linux/
export CHROMIUM="${CHROMIUM:-/usr/bin/chromium}"
unset NET VM_FLAGS PART1
python3 platform/c-dev/site_export.py "$archive" "$(cut -d' ' -f1 platform/distribution/rc2/SHA256SUMS)" "$work/sites"
if [[ -n "${COURSE_DB:-}" ]]; then
  ln -s "$(realpath "$COURSE_DB")" "$work/cf"
  python3 "$lab/stage.py" "$work/sites" "$work/cf"
else
  python3 "$lab/stage.py" "$work/sites"
fi
python3 "$lab/variants.py" "$work/sites"
server=$PWD/$lab/server.py
(cd "$work/sites" && exec python3 "$server" 8422) >"$work/server.log" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
sleep 1
kill -0 "$pid"
for i in 1 2; do node "$lab/cold/capture.cjs" "$work" "donor$i"; done
for i in 1 2 3 4 5; do
  cases=(resume minimal)
  if ((i % 2 == 0)); then cases=(minimal resume); fi
  for variant in "${cases[@]}"; do
    node "$lab/run.cjs" "$variant" 1 "$i" >>"$work/results.jsonl" 2>>"$work/results.log"
  done
done
bash "$lab/cold/extra.sh" "$work"
python3 -B "$lab/cold/tables.py" "$work/results.jsonl" "$work"
