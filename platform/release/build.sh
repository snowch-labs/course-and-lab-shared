#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Capture and test the paired course on a fresh runner. This is
# platform/rc6-build/capture.sh with the revisions, site and pins taken from
# the environment. The release workflow sets them from manifest.json.
set -euo pipefail
umask 077
: "${COURSE_REVISION:?}" "${RUNTIME_REVISION:?}" "${SITE_URL:?}"
export SHARED="$PWD/runtime"
cd course
test "$(git rev-parse HEAD)" = "$COURSE_REVISION"
test "$(git -C "$SHARED" rev-parse HEAD)" = "$RUNTIME_REVISION"
export NODE_PATH="$PWD/.work/shared/templates/minimal-lab/tests/node_modules"
export REVIEW_INPUTS="$PWD/.work/inputs" HELPER="$PWD/.work/tools/session" TCC="$PWD/.work/tools/src"
npm ci --prefix .work/shared/templates/minimal-lab/tests --ignore-scripts --no-audit --no-fund
python3 -B build.py live
# verify checks every file against the course's reviewed pins. capture.sh also
# checked pages.sha256, which approves manual Pages deployment of the course and
# so lags lesson changes. A pipeline release does not need it.
python3 -B build.py verify
mkdir "$REVIEW_INPUTS"
while read -r pin name; do
  case "$name" in
    musl.tar.gz) file=m/musl/musl_1.2.3.orig.tar.gz ;;
    tcc.dsc) file=t/tcc/tcc_0.9.27+git20200814.62c30a4a-1.dsc ;;
    tcc_*.tar.*) file=t/tcc/$name ;;
    *) exit 1 ;;
  esac
  curl -qfsS --retry 3 --max-time 120 "https://deb.debian.org/debian/pool/main/$file" -o "$REVIEW_INPUTS/$name"
  echo "$pin  $REVIEW_INPUTS/$name" | sha256sum --strict -c -
done < experiments/rc6/static/inputs.sha256
# Keep compilation and clean capture offline with Debian's original licence texts.
docker build -t release-tools - <<'DOCKER'
FROM debian@sha256:110eb7328fd5fe79e6ffe98b9049db1d444f645f6978f5b3575aefdf998d4dea
RUN apt-get update -qq && apt-get install --no-install-recommends -qy gcc-14=14.2.0-19 gcc libc6-dev make patch python3 bzip2 xz-utils chromium
DOCKER
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD:$PWD" -w "$PWD" -v "$SHARED:$SHARED:ro" -v /dev/shm:/dev/shm \
  -v "$(command -v node):/usr/local/bin/node:ro" -e HOME=/tmp \
  -e NODE_PATH -e REVIEW_INPUTS -e HELPER -e TCC -e SHARED release-tools bash -euc '
    umask 077
    chromium --version
    sha256sum /usr/share/common-licenses/{GPL-2,LGPL-2,LGPL-2.1}
    bash experiments/rc6/static/rebuild.sh "$REVIEW_INPUTS" "$PWD/.work/tools" \
      "$SHARED/platform/experiments/rc5-profile/session.c" >/tmp/compiler.log
    tail -2 /tmp/compiler.log
    node experiments/rc6/bench.cjs +staged static >.work/private.jsonl
  '
export CHROMIUM="$(command -v google-chrome)"
google-chrome --version
record=$(tail -1 .work/private.jsonl)
dir=$(jq -er .dir <<<"$record")
pin=$(jq -er .sha256 <<<"$record")
node experiments/rc6/static/check.cjs "$dir" "$pin"
# Only the capture, descriptor and matching hosted binding vary.
course=$(basename "$(git remote get-url origin)" .git)
fixed=$(grep -vE "  $course/linux/site/(prepared\.gz|trial\.mjs|profile-data\.mjs)$" "$dir/SHA256SUMS" | sha256sum)
echo "Fixed inventory SHA-256 ${fixed%% *}"
if [[ -n "${EXPECT_FIXED:-}" && "${fixed%% *}" != "$EXPECT_FIXED" ]]; then
  grep -E "  $course/(index.html|chapters/|review/)" "$dir/SHA256SUMS"
  echo "Unexpected fixed inventory $fixed" >&2
  exit 1
fi
node - "$dir/web/$course/linux/site" "$record" <<'JS'
const assert = require('node:assert/strict');
const fs = require('node:fs');
const sha = b => require('node:crypto').createHash('sha256').update(b).digest('hex');
const read = name => fs.readFileSync(process.argv[2] + '/' + name);
const spec = JSON.parse(process.argv[3]).descriptor;
assert.equal(sha(read('prepared.gz')), spec.sha256);
assert.equal(read('trial.mjs').toString(),
  'export const spec=' + JSON.stringify(spec) + ',options={tiny:true,stdin:true};\n');
const binding = JSON.stringify([process.env.SITE_URL, spec]);
const suffix = 'export const hosted=' + JSON.stringify(binding) + ';\n';
const profile = read('profile-data.mjs').toString();
assert.ok(profile.endsWith(suffix));
const fixed = sha(profile.slice(0, -suffix.length));
console.log('Profile SHA-256 without the binding', fixed);
if (process.env.EXPECT_PROFILE) assert.equal(fixed, process.env.EXPECT_PROFILE);
JS
out=/dev/shm/release-sealed
mkdir "$out"
bash experiments/rc6/static/assemble.sh "$dir" "$pin" "$out"
if [[ -n "${EXPECT_SOURCE:-}" ]]; then
  echo "$EXPECT_SOURCE  $out/source.tar" | sha256sum -c -
fi
cp "$dir/SHA256SUMS" "$out/"
