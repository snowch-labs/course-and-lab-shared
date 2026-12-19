#!/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
here="$PWD/platform/rc5-release"
work="${RUNNER_TEMP:?}/rc5"
mkdir "$work"
export CHROMIUM="${CHROMIUM:-$(command -v google-chrome)}"
export NODE_PATH="$PWD/templates/minimal-lab/tests/node_modules"
npm ci --prefix templates/minimal-lab/tests --ignore-scripts --no-audit --no-fund
python3 -B -m unittest discover -s "$here"
python3 -B - "$work" <<'PY'
import sys
from pathlib import Path
from pages.rc4 import fetch, FILES
for name in FILES:
    fetch(Path(sys.argv[1]), name)
PY
cd "$work"
python3 -B "$here/build.py" . candidate
cmp "$here/archives.sha256" candidate/SHA256SUMS
mkdir web source
tar xf candidate/complete-offline-release.tar -C web
tar xf candidate/complete-corresponding-source.tar -C source
(cd web && sha256sum -c --quiet SHA256SUMS)
(cd web/site && sha256sum -c --quiet SHA256SUMS && sha256sum -c --quiet terms.sha256)
(cd source && sha256sum -c --quiet SHA256SUMS)
cmp web/sources/complete-corresponding-source.tar candidate/complete-corresponding-source.tar
cmp source/rc4/complete-corresponding-source.tar complete-corresponding-source.tar
python3 -B source/rc5/build.py . reproduced
for archive in candidate/*.tar; do cmp "$archive" "reproduced/${archive#candidate/}"; done
python3 -m http.server 8795 --bind 127.0.0.1 --directory web > http.log 2>&1 &
pid=$!
trap 'kill "$pid"' EXIT
for i in {1..30}; do
  if curl -fsS http://127.0.0.1:8795/site/index.html >/dev/null 2>&1; then break; fi
  sleep 1
done
kill -0 "$pid"
node "$here/smoke.cjs" http://127.0.0.1:8795/
cat candidate/SHA256SUMS
