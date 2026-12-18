#!/bin/bash
# SPDX-License-Identifier: MIT
# Recreate the changed Fast components from the verified production intermediate.
set -euo pipefail
umask 077
here=$(dirname "$(realpath "$0")")
e="$here/../experiments"
w=$(realpath -m "$1")
[[ "$w/" != "$(realpath "$here/../..")/"* ]]
mkdir "$w"
: "${SITE:?}" "${CACHE:?}" "${BUILD:?}" "${V64:?}" "${PARENT:?}"
export DIRECT_BUILD="$w/direct" TRIAL_DISKS="$w/disks" BUILDS="$w/builds"
export CORE="$w/core" HARDENED="$w/kernel1/check" HELPERS="$w/helpers"
mkdir "$TRIAL_DISKS" "$BUILDS"
mkdir "$w/initial"
TMPDIR="$w/initial" python3 -B "$e/small-linux/rebuild.py" "$CACHE" "$w/initial"
cp "$w/initial/check/lz4."{bin,config} "$TRIAL_DISKS/"
for i in 1 2; do
    mkdir "$w/kernel$i"
    TMPDIR="$w/kernel$i" python3 -B "$e/harden-linux/build.py" "$CACHE" "$w/kernel$i"
    cmp "$HARDENED/lz4.bin" "$w/kernel$i/check/lz4.bin"
    cmp "$HARDENED/lz4.config" "$w/kernel$i/check/lz4.config"
done
python3 -B "$here/kernel_update.py" "$w/kernel1"
export RC4_KERNEL="$w/kernel1/updated"
unset CPATH LIBRARY_PATH HOSTCFLAGS
bash "$e/debian-startup/link.sh" "$BUILD" "$DIRECT_BUILD" direct
python3 -B "$e/debian-startup/disk.py" "$SITE" "$TRIAL_DISKS" direct
python3 -B "$e/small-linux/helpers.py" "$HELPERS" "$BUILD" "$DIRECT_BUILD"
python3 -B "$e/small-linux/images.py" "$SITE" "$HELPERS" "$TRIAL_DISKS"
bash "$e/kernel-startup/build.sh" "$V64" "$CORE"
bash "$e/emulator-lz4/opcode/build.sh" "$BUILDS/index" index
python3 -B "$here/candidate.py" "$w/result"
