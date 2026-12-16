#!/bin/bash
set -euo pipefail
cd "$RUNNER_TEMP"
mkdir release-out
test "$(git -C "$GITHUB_WORKSPACE" rev-parse HEAD)" = "$GITHUB_SHA"
test -z "$(git -C "$GITHUB_WORKSPACE" status --porcelain)"
dist="$GITHUB_WORKSPACE/platform/distribution"
python3 -B "$dist/rc3/recipe.py" "$PWD/recipient"
docker run --rm --shm-size=1g -v "$PWD/recipient:/source:ro" -v "$PWD/recipient/platform/distribution/ci:/ci:ro" -v "$PWD/release-out:/out" \
  debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 bash /ci/build.sh
cd release-out
test -f output.sha256 && test ! -L output.sha256
cmp "$dist/rc3/output.sha256" output.sha256
echo 'Verified both rc.3 profiles, matching sources, reproducibility and Chromium. Publication disabled.' >> "$GITHUB_STEP_SUMMARY"
cat output.sha256 >> "$GITHUB_STEP_SUMMARY"
