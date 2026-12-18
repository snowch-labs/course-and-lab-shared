#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
umask 077
cd "${GITHUB_WORKSPACE:?}"
ci="$PWD/platform/fast-ci"
work=$(mktemp -d "${RUNNER_TEMP:?}/publish.XXXXXXXX")
out="$RUNNER_TEMP/rc4-assets"
mkdir "$out"
container=
cleanup() {
    if [[ -n "$container" ]]; then docker rm -f "$container" >/dev/null; fi
    rm -rf -- "$work"
}
trap cleanup EXIT
python3 -B "$ci/rc4_guard.py" "$work"
python3 -B platform/distribution/source_check.py
python3 -B -m unittest discover -s platform/rc4-publish -v
image=debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0
grep -Fxq "image=$image" "$ci/run.sh"
container=$(docker create --shm-size=1g \
  -v "$work/recipient:/source:ro" -v "$work/recipient/platform/distribution/ci:/ci:ro" \
  -v "$work/fast:/fast-src:ro" -v "$PWD/platform/binary-release:/delivery:ro" \
  -v "$ci:/audit:ro" "$image" bash /audit/build.sh)
docker start -a "$container" 2>&1 | sed -u 's/^/build | /'
test "$(docker inspect -f '{{.State.ExitCode}}' "$container")" = 0
for name in SHA256SUMS complete-corresponding-source.tar complete-offline-release.tar; do
    docker cp "$container:/work/result-two/$name" "$out/$name"
done
python3 -B "$ci/rc4_guard.py"
