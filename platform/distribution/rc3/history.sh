#!/bin/bash
# Historical correction verification, isolated from the successor outputs.
set -euo pipefail
archive=$(realpath "$1")
repo=$(realpath "$2")
work=$(realpath -m "$3")
mkdir -m700 "$work"
cd "$(dirname "$(realpath "$0")")/../../correspondence"
export PYTHONDONTWRITEBYTECODE=1
python3 - "$work" <<'PY'
import json, sys
from pathlib import Path
from history import DATES, fetch, verify
from subprocess import CalledProcessError
root = Path(sys.argv[1])
for lock in ['historic','extra']:
    record = json.loads(Path(lock+'.json').read_bytes())
    for key,parts in record.get('files',record).items():
        for part in parts:
            dest = root/Path(part['path']).name
            for url in ['https://deb.debian.org/debian/'] + [
                    'https://snapshot.debian.org/archive/debian/'+date+'/' for date in DATES.values()]:
                try:
                    verify(fetch(dest,url+part['path']),part['sha256'])
                    break
                except CalledProcessError:
                    continue
            else:
                raise ValueError(key)
PY
curl -fsSL --proto '=https' --proto-redir '=https' --retry 3 \
  https://static.rust-lang.org/dist/2026-07-09/rust-src-1.97.0.tar.xz -o "$work/rust-src-1.97.0.tar.xz"
python3 assets.py "$archive" "$work" "$repo" "$work/assets"
python3 delivery.py "$archive" "$work/assets" "$work/preview"
python3 guard.py "$work/preview"
ASSETS="$work/assets" PREVIEW="$work/preview" python3 -m unittest -v
