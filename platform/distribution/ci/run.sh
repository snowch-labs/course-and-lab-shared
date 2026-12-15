#!/bin/bash
set -euo pipefail
cd "$RUNNER_TEMP"
mkdir release-out
test "$(git -C "$GITHUB_WORKSPACE" rev-parse HEAD)" = "$GITHUB_SHA"
test -z "$(git -C "$GITHUB_WORKSPACE" status --porcelain)"
dist="$GITHUB_WORKSPACE/platform/distribution"
docker run --rm --shm-size=1g -v "$GITHUB_WORKSPACE:/source:ro" -v "$dist/ci:/ci:ro" -v "$PWD/release-out:/out" \
  debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 bash /ci/build.sh
cd release-out/candidate
test ! -L "$PWD"
for file in SHA256SUMS v64-c-dev-0.1.0-rc.2.tar; do test -f "$file" && test ! -L "$file" || exit 1; done
cmp "$dist/rc2/SHA256SUMS" SHA256SUMS
sha256sum -c SHA256SUMS
echo 'Two byte-identical builds passed licence, inventory, HTTP delivery and Chromium checks.' >> "$GITHUB_STEP_SUMMARY"
cat SHA256SUMS >> "$GITHUB_STEP_SUMMARY"
