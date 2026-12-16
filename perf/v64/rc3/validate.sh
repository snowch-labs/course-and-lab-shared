#!/bin/bash
# One persistent profile per pair, a new Chromium process and guest per trial.
set -eu
d=${1:?private working directory}
unset VM_FLAGS SITE NET DIAGNOSTIC PART1
case ${2:?matrix or course} in
  matrix)
    for item in '1 local' '2 80,50' '3 50,25' '4 local' '5 80,50'; do
      set -- $item
      if [[ $2 == local ]]; then unset NET; else export NET=$2; fi
      node perf/v64/run.cjs candidate 1 "$1" cold,warm >"$d/pair$1.jsonl" 2>"$d/pair$1.log"
      tail -3 "$d/pair$1.log"
    done ;;
  course)
    node perf/v64/run.cjs baseline 1 1 cold >"$d/course1.json" 2>"$d/course1.log"
    PART1="$d/cf" node perf/v64/run.cjs courseCandidate 1 1 cold >"$d/course2.json" 2>"$d/course2.log" ;;
  *) exit 2 ;;
esac
