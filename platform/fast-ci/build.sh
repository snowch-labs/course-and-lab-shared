#!/bin/bash
# SPDX-License-Identifier: MIT
# Run only in the temporary pinned container. No runner output volume.
set -euo pipefail
mkdir /out
# Retain the exact parent toolchain environment for both Fast builds.
source /ci/build.sh
cd /source
cmp /out/output.sha256 platform/distribution/rc3/output.sha256
python3 -B /delivery/package_rc3.py /work/production/result2 /work/parent
python3 -B /delivery/candidate.py /work/parent
export PARENT=/work/parent/complete-corresponding-source.tar
export SITE=/work/production/result2/site CACHE=/work/new-inputs
export BUILD=/work/production/check/build1 V64=/work/production/v64-2
# Only discard container-local intermediates after parent archive verification.
rm -rf -- /work/intermediate /work/history /work/guest /work/cache /work/review \
    /work/production/result2/sources /work/production/result2/complete-offline-release.tar \
    /work/production/check/disk{1,2} /work/production/v64-1
rm -- /work/parent/{base-corresponding-source,c-dev-corresponding-source,complete-offline-release}.tar
apt-get install -y --no-install-recommends libelf1t64 zstd
umask 077
cd /fast-src
p=platform/fast-release
python3 -B -m unittest discover -s "$p" -v
prefix=/work/kbuild
bash /audit/tools.sh platform/experiments/small-linux/build-tools.sha256 "$prefix"
export PATH="$prefix/usr/bin:$PATH" M4="$prefix/usr/bin/m4" BISON_PKGDATADIR="$prefix/usr/share/bison"
export LD_LIBRARY_PATH="$prefix/usr/lib/x86_64-linux-gnu:$LD_LIBRARY_PATH"
for trial in one two; do
    dir="/work/$trial"
    CPATH="$prefix/usr/include" HOSTCFLAGS="-I$prefix/usr/include" \
        LIBRARY_PATH="$prefix/usr/lib/x86_64-linux-gnu" bash "$p/rebuild.sh" "$dir"
    mv "$dir/result" "/work/result-$trial"
    rm -rf -- "$dir"
done
diff -qr /work/result-one /work/result-two
rm -rf -- /work/result-one
result=/work/result-two
python3 -B "$p/verify.py" "$result"
bash platform/distribution/rc3/relink-kmod.sh "$result/base-corresponding-source.tar"
python3 -B "$p/recovery.py" backup "$result" /work/recovery.tar.zst
cmp "$result/output.sha256" "$p/output.sha256"
