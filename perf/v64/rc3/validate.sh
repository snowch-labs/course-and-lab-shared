#!/bin/bash
# One persistent profile per pair, a new Chromium process and guest per trial.
set -eu
d=${1:?private working directory}
unset VM_FLAGS SITE NET DIAGNOSTIC PART1
case ${2:?matrix or course} in
  matrix)
    for item in '1 80,50' '2 local' '3 50,25' '4 local' '5 80,50'; do
      set -- $item
      if [[ $2 == local ]]; then unset NET; else export NET=$2; fi
      variants='minimal combined'
      if (( $1 % 2 == 0 )); then variants='combined minimal'; fi
      for arm in $variants; do
        result=$d/$arm$1.jsonl
        if [[ -s $result ]]; then
          test "$(wc -l < "$result")" = 2 || exit 1
          continue
        fi
        node perf/v64/run.cjs "$arm" 1 "$1" cold,warm >"$result" 2>"$d/$arm$1.log"
        tail -3 "$d/$arm$1.log"
      done
    done
    for arm in boot gcc; do
      NET=80,50 node perf/v64/run.cjs "$arm" 1 6 cold >"$d/$arm.jsonl" 2>"$d/$arm.log"
    done ;;
  course)
    node perf/v64/run.cjs baseline 1 1 cold >"$d/course1.json" 2>"$d/course1.log"
    PART1="$d/cf" node perf/v64/run.cjs courseCandidate 1 1 cold >"$d/course2.json" 2>"$d/course2.log" ;;
  *) exit 2 ;;
esac
