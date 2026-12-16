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
out=$(mktemp -d "$scratch/cpu.XXXXXXXX")
echo "Private results in $out"
unset CPU_PROFILE SYNC_JIT READS JIT TRIAL SECTORS CD_DELAY_MS TRACE PREFETCH NO_FLOPPY ON_COMPILE
: "${BUILD_TRACE:?Use the private build.json from the compilation trials}"
cp "$BUILD_TRACE" "$out/build.json"
export HTTP_GZIP=1 DEBUG_GUEST=1 SECTORS=1 CD_DELAY_MS=40 ON_COMPILE=1 PREFETCH="$out/build.json"
measure() {
    name=$1
    shift
    echo "Running $name"
    env "$@" timeout 260 node "$p/boot.cjs" "$DIRECT_SITE" direct > "$out/$name.out" 2> "$out/$name.log"
}
measure baseline
measure profile CPU_PROFILE="$out/profile.cpu"
measure tools CPU_PROFILE="$out/tools.cpu" TRIAL=cc-first
measure sync1 SYNC_JIT=1
measure default1
measure default2
measure sync2 SYNC_JIT=1
measure loader CPU_PROFILE="$out/loader.cpu" TRIAL=loader
python3 -B "$p/cpu_report.py" "$DIRECT_SITE" "$OPENBSD_INPUTS/bsd" \
    "$out/profile.out" "$out/tools.out" "$out/loader.out"
