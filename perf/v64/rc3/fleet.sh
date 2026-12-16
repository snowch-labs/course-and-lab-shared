#!/bin/bash
set -eu
d=${1:?private working directory}
unset NET VM_FLAGS SITE DIAGNOSTIC PART1
for spec in '2 cycle shared' '2 concurrent separate' '2 concurrent shared' '4 concurrent shared'; do
  set -- $spec
  name=fleet-$1-$2-$3
  node perf/v64/cold/fleet.cjs "$@" fresh >"$d/$name.json" 2>"$d/$name.log" || echo "$name failed"
done
