#!/bin/bash
# Keep the recipe embedded in the historical correction unchanged.
# The historical publisher still receives only its two pinned files.
set -euo pipefail
umask 077
stage=no
if [[ $# == 1 && $1 == --stage-rc3 ]]; then
    stage=yes
elif [[ $# != 0 ]]; then
    exit 2
fi
cd "$RUNNER_TEMP"
test "$(git -C "$GITHUB_WORKSPACE" rev-parse HEAD)" = "$GITHUB_SHA"
test -z "$(git -C "$GITHUB_WORKSPACE" status --porcelain)"
dist="$GITHUB_WORKSPACE/platform/distribution"
correction="$GITHUB_WORKSPACE/platform/corrections"
# The earlier correction embeds the then-current recipe. Reconstruct its
# original inputs separately so future rc.3 changes cannot alter that tar.
frozen=e8376b484d5257b3335ac2a6a81ba2315a4d3c8a
if ! git -C "$GITHUB_WORKSPACE" cat-file -e "$frozen^{commit}" 2>/dev/null; then
    git -C "$GITHUB_WORKSPACE" fetch --no-tags --depth=1 origin "$frozen"
fi
mkdir frozen
git -C "$GITHUB_WORKSPACE" archive "$frozen" -- LICENSE platform/distribution platform/c-dev \
    platform/profiles platform/correspondence platform/experiments/musl-boot templates/browser-linux \
    platform/corrections | tar -xf - -C frozen
git -C frozen init -q
git -C frozen add -f .
python3 -B frozen/platform/distribution/source_check.py
python3 -B "$dist/source_check.py"
python3 -B "$dist/rc3/recipe.py" "$PWD/recipient"
mkdir release-out historical
revision=ad11c4afdd2ce6c0e6604864dd9927b46d0c1f47
if ! git -C "$GITHUB_WORKSPACE" cat-file -e "$revision^{commit}" 2>/dev/null; then
    git -C "$GITHUB_WORKSPACE" fetch --no-tags --depth=1 origin "$revision"
fi
for path in platform/distribution/ci/{NOTICE.md,assemble.py} platform/c-dev/{layer.py,debian.lock.json}; do
    git -C "$GITHUB_WORKSPACE" show "$revision:$path" > "historical/${path##*/}"
done

# Match the production image and mounts in distribution/ci/run.sh. Keep the
# exact recipient build and the final digest comparison for the successor.
image=debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0
grep -Fq "$image bash /ci/build.sh" "$dist/ci/run.sh"
docker run --rm -e "STAGE_RC3=$stage" --shm-size=1g \
    -v "$PWD/recipient:/source:ro" -v "$PWD/recipient/platform/distribution/ci:/ci:ro" \
    -v "$GITHUB_WORKSPACE/platform/binary-release:/delivery:ro" \
    -v "$PWD/frozen:/frozen:ro" -v "$PWD/frozen/platform/corrections:/correction:ro" -v "$PWD/historical:/historical:ro" \
    -v "$PWD/release-out:/out" "$image" bash -euc '
        bash /ci/build.sh
        cd /frozen
        git config --global --add safe.directory /frozen
        python3 -B -m unittest discover -s /correction -v
        python3 -B /correction/prepare.py /work/history /historical \
            /work/intermediate/v64-c-dev-0.1.0-rc.2.tar /work/correction
        cp /work/correction/SHA256SUMS /out/correction.sha256
        chmod 644 /out/correction.sha256
        mkdir /out/source
        cp /work/correction/v64-0.1.0-rc.2-sources.1.tar /work/correction/SHA256SUMS /out/source/
        chmod 755 /out/source
        chmod 644 /out/source/*
        if [[ "$STAGE_RC3" == yes ]]; then
            cd /source
            python3 -B /delivery/package_rc3.py /work/production/result2 /work/first-release
            python3 -B /delivery/candidate.py /work/first-release
            cp /work/first-release/SHA256SUMS /work/first-release.sha256
            rm -r -- /work/first-release
            python3 -B /delivery/package_rc3.py /work/production/result2 /out/rc3
            cmp /work/first-release.sha256 /out/rc3/SHA256SUMS
            chmod 755 /out/rc3
            chmod 644 /out/rc3/*
        fi
    '
cd release-out
for file in output.sha256 correction.sha256; do
    test -f "$file" && test ! -L "$file"
done
cmp "$dist/rc3/output.sha256" output.sha256
cmp "$correction/expected.sha256" correction.sha256
python3 -B "$GITHUB_WORKSPACE/platform/source-release/recovery.py" verify "$PWD/source"
echo 'Verified both profiles and the exact local correction. No Actions artifact uploaded.' >> "$GITHUB_STEP_SUMMARY"
cat output.sha256 correction.sha256 >> "$GITHUB_STEP_SUMMARY"

if [[ "$stage" == yes ]]; then
    python3 -B "$GITHUB_WORKSPACE/platform/binary-release/candidate.py" "$PWD/rc3"
fi
