#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
umask 077
cd "${GITHUB_WORKSPACE:?}"
ci="$PWD/platform/fast-ci"
work=$(mktemp -d "${RUNNER_TEMP:?}/fast.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
python3 -B "$ci/rc4_guard.py" "$work"
python3 -B platform/distribution/source_check.py
python3 -B -m unittest discover -s "$ci" -v
image=debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0
grep -Fq "$image bash /ci/build.sh" platform/distribution/ci/run.sh
# No host output mounts, credentials, persistent caches or workflow commands from build logs.
docker run --rm --shm-size=1g \
  -v "$work/recipient:/source:ro" -v "$work/recipient/platform/distribution/ci:/ci:ro" \
  -v "$work/fast:/fast-src:ro" -v "$PWD/platform/binary-release:/delivery:ro" \
  -v "$ci:/audit:ro" \
  "$image" bash /audit/build.sh 2>&1 | sed -u 's/^/build | /'
python3 -B "$ci/rc4_guard.py"
{
  echo 'Verified private rc.4 builds, source, Chromium and local recovery. No publication.'
  echo "$GITHUB_SHA"
  cat platform/fast-release/output.sha256
} >> "${GITHUB_STEP_SUMMARY:?}"
