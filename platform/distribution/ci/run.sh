#!/bin/bash
set -euo pipefail
cd "$RUNNER_TEMP"
mkdir release-out
git init -q source
git -C source fetch --depth=1 https://github.com/snowch-labs/course-and-lab-shared.git c078e4ed06b0e339dbe14540a4de90c58d652828
git -C source checkout --detach FETCH_HEAD
ci="$GITHUB_WORKSPACE/platform/distribution/ci"
docker run --rm --shm-size=1g -v "$PWD/source:/source:ro" -v "$ci:/ci:ro" -v "$PWD/release-out:/out" \
  debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 bash /ci/build.sh
cd release-out/candidate
test ! -L "$PWD"
for file in SHA256SUMS v64-c-dev-0.1.0-rc.1.tar; do test -f "$file" && test ! -L "$file" || exit 1; done
cmp "$ci/SHA256SUMS" SHA256SUMS
sha256sum -c SHA256SUMS
echo 'Two byte-identical builds passed licence, inventory and browser checks.' >> "$GITHUB_STEP_SUMMARY"
cat SHA256SUMS >> "$GITHUB_STEP_SUMMARY"
