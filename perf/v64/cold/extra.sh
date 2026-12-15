#!/bin/bash
# Run at the repository root after the controlled pairs. All writes go to private scratch.
set -eu
work=${1:?private scratch directory}
export NODE_PATH="$PWD/templates/minimal-lab/tests/node_modules"
export SITE=http://127.0.0.1:8422/course/linux/
export DONOR="$work/donor1.json"
lab=perf/v64
python3 "$lab/cold/share.py" "$work/sites"
node "$lab/cold/failures.cjs" "$work" >>"$work/failures.jsonl"
function run_fleet_probe() {
  node "$lab/cold/fleet.cjs" "$@" >>"$work/fleet.jsonl" 2>>"$work/fleet.log" || echo "Failed case $*"
}
run_fleet_probe 2 concurrent shared
run_fleet_probe 2 concurrent separate
run_fleet_probe 2 sequential shared
run_fleet_probe 2 staggered shared
run_fleet_probe 4 concurrent shared
run_fleet_probe 5 cycle shared
run_fleet_probe 1 sequential shared validate
function run_guest_trial() {
  node "$lab/run.cjs" "$@" >>"$work/results.jsonl" 2>>"$work/results.log"
}
if [[ -d "$work/cf" ]]; then
  PART1="$work/cf" run_guest_trial resumeCourse 1 1 cold
fi
NET=20,100 run_guest_trial resume 1 6 cold
DIAGNOSTIC=1 NET=50,25 run_guest_trial resume 1 7 cold
NET=100,10 run_guest_trial resume 1 8 cold
DIAGNOSTIC=1 NET=50,25 run_guest_trial minimal 1 7 cold
