#!/bin/bash
# Keep the recipe embedded in the historical correction unchanged.
# Only the two digest-locked files leave the container for local tests or release.
set -euo pipefail
umask 077
cd "$RUNNER_TEMP"
test "$(git -C "$GITHUB_WORKSPACE" rev-parse HEAD)" = "$GITHUB_SHA"
test -z "$(git -C "$GITHUB_WORKSPACE" status --porcelain)"
dist="$GITHUB_WORKSPACE/platform/distribution"
correction="$GITHUB_WORKSPACE/platform/corrections"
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
docker run --rm --shm-size=1g \
    -v "$PWD/recipient:/source:ro" -v "$PWD/recipient/platform/distribution/ci:/ci:ro" \
    -v "$correction:/correction:ro" -v "$PWD/historical:/historical:ro" \
    -v "$PWD/release-out:/out" "$image" bash -euc '
        bash /ci/build.sh
        cd /source
        git config --global --add safe.directory /source
        python3 -B -m unittest discover -s /correction -v
        python3 -B /correction/prepare.py /work/history /historical \
            /work/intermediate/v64-c-dev-0.1.0-rc.2.tar /work/correction
        cp /work/correction/SHA256SUMS /out/correction.sha256
        chmod 644 /out/correction.sha256
        mkdir /out/source
        cp /work/correction/v64-0.1.0-rc.2-sources.1.tar /work/correction/SHA256SUMS /out/source/
        chmod 755 /out/source
        chmod 644 /out/source/*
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
