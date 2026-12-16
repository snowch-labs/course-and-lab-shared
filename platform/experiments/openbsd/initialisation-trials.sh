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
out=$(mktemp -d "$scratch/launch.XXXXXXXX")
echo "Private results in $out"
unset SYNC_JIT CPU_PROFILE READS JIT TRIAL SECTORS CD_DELAY_MS TRACE PREFETCH NO_FLOPPY ON_COMPILE
export DEBUG_GUEST=1 HTTP_GZIP=1
if [ -n "${BUILD_TRACE:-}" ]; then
    cp "$BUILD_TRACE" "$out/build.json"
else
    TRIAL=split TRACE="$out/base.json" node "$p/boot.cjs" "$DIRECT_SITE" direct \
        > "$out/train.out" 2> "$out/train.log"
    python3 -B "$p/working_set.py" "$out/train.out" "$out/base.json" "$out"
fi
export SECTORS=1 CD_DELAY_MS=40 ON_COMPILE=1 PREFETCH="$out/build.json"
sha256sum "$PREFETCH"
i=0
for trial in cc-first ld-first loader-trace clang-phases link-driver frontend precheck batch edit validation; do
    i=$((i + 1))
    if [ -n "${ONLY:-}" ] && [ "$ONLY" != "$trial" ]; then continue; fi
    name=$(printf '%02d' "$i")
    echo "Running $name $trial"
    TRIAL="$trial" READS="$out/$name.reads" timeout 225 node "$p/boot.cjs" "$DIRECT_SITE" direct \
        > "$out/$name.out" 2> "$out/$name.log"
done
set -- "$out"/[0-9][0-9].out
test -s "$1" || { echo "Unknown trial" >&2; exit 1; }
python3 -B "$p/startup_io.py" "$DIRECT_SITE" "$@"
