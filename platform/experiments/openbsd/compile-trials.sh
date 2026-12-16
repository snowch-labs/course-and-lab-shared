#!/bin/sh
# Private OpenBSD experiments. Supply the two sites from build.py and an
# empty scratch location outside the checkout. No downloads or uploads.
set -eu
umask 077
: "${DIRECT_SITE:?}" "${SMALL_SITE:?}" "${SCRATCH:?}" "${CHROMIUM:?}" "${NODE_PATH:?}"
p=$(CDPATH= cd "$(dirname "$0")" && pwd -P)
scratch=$(CDPATH= cd "$SCRATCH" && pwd -P)
case "$scratch/" in
  "${p%/platform/experiments/openbsd}/"*) echo "Use scratch outside the checkout" >&2; exit 1 ;;
esac
python3 -B "$p/verify_trials.py" "${OPENBSD_INPUTS:?}" "${OFFLINE:?}" "$DIRECT_SITE" "$SMALL_SITE"
out=$(mktemp -d "$scratch/compile.XXXXXXXX")
echo "Private results in $out"
unset SYNC_JIT CPU_PROFILE JIT TRIAL SECTORS CD_DELAY_MS TRACE PREFETCH NO_FLOPPY ON_COMPILE
export DEBUG_GUEST=1 HTTP_GZIP=1
measure() {
    name=$1
    shift
    mode=direct
    site=$DIRECT_SITE
    if [ "$name" = 07 ]; then mode=small; site=$SMALL_SITE; fi
    echo "Running $name"
    env "$@" node "$p/boot.cjs" "$site" "$mode" > "$out/$name.out" 2> "$out/$name.log"
    cat "$out/$name.out"
}
whole() {
    measure "$@" CD_DELAY_MS=40 ON_COMPILE=1 PREFETCH="$out/build.json"
}
measure 01 TRIAL=split TRACE="$out/base.json"
python3 -B "$p/working_set.py" "$out/01.out" "$out/base.json" "$out"
measure 02 TRIAL=init TRACE="$out/init.json"
measure 03 SECTORS=1 TRIAL=split TRACE="$out/cached.json"
measure 04 SECTORS=1 CD_DELAY_MS=40 ON_COMPILE=1 PREFETCH="$out/object.json"
whole 05 SECTORS=1
whole 06 SECTORS=1 JIT=x64_recompile_misses=4096
measure 07 SECTORS=1 TRACE="$out/small.json"
whole 08 TRIAL=prepare
whole 09 TRIAL=lesson

# Five matched pairs in alternating order. A new browser and guest for
# each measurement, with a second independent build inside that guest.
for i in 1 2 3 4 5; do
    case "$i" in
        1|3|5) whole "10a$i"; whole "10b$i" SECTORS=1 ;;
        2|4) whole "10b$i" SECTORS=1; whole "10a$i" ;;
    esac
done
python3 -B "$p/summarise.py" "$out"
