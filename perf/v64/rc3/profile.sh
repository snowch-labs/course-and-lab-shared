#!/bin/bash
# Use a private export with variants.py already run and the loopback server up.
set -eu
d=${1:?private working directory}
dir=$d/sites/course/linux
unset NET VM_FLAGS SITE
export DIAGNOSTIC=1
cp "$dir/trace.mjs" "$d/original.mjs"
trap 'cp "$d/original.mjs" "$dir/trace.mjs"' EXIT
for mode in stock single sync control; do
  case $mode in
    single) sed 's/loglevel=7/nr_cpus=1 loglevel=7/' "$d/original.mjs" ;;
    sync) sed 's/cpu_cores: 1,/cpu_cores: 1, ir_sync_publication: true,/' "$d/original.mjs" ;;
    *) cat "$d/original.mjs" ;;
  esac >"$dir/trace.mjs"
  node perf/v64/run.cjs trace 1 1 cold >"$d/$mode.json" 2>"$d/$mode.log"
  tail -3 "$d/$mode.log"
done
