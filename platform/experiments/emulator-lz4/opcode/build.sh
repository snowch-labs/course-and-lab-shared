#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail
umask 077
here=$(dirname "$(realpath "$0")")
src=$(realpath "$V64")
out=$(realpath -m "$1")
kind=$2
[[ "$out/" != "$(realpath "$here/../../../..")/"* ]]
mkdir "$out"
export SOURCE_DATE_EPOCH=1765584000 CARGO_NET_OFFLINE=true
parts=(.cargo src/rust tools/rust-lld-wrapper Cargo.toml Cargo.lock build/jit-defaults
       build/softfloat.o build/zstddeclib.o LICENSE LICENSE.MIT)
for trial in a b; do
    mkdir "$out/$trial"
    cd "$src"
    cp -R --parents "${parts[@]}" "$out/$trial/"
    cd "$out/$trial"
    [[ -z $(find . ! -type f ! -type d -print -quit) ]]
    find "${parts[@]}" -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum >inputs
    echo '477ff814709089b314070e4e396465f6a7cebeeb21ef61f225dcac34cdc418da  inputs' | sha256sum -c -
    cmp LICENSE "$SITE/licences/emulator/LICENSE"
    cmp LICENSE.MIT "$SITE/licences/emulator/LICENSE.MIT"
    python3 "$here/../../kernel-startup/threshold.py" "$PWD"
    python3 "$here/index.py" "$kind"
    if [[ $kind == wide ]]; then python3 "$here/../followup/expand.py"; fi
    cmp tools/rust-lld-wrapper "$src/tools/rust-lld-wrapper"
    export CARGO_ENCODED_RUSTFLAGS="--remap-path-prefix=$PWD=/v64"$'\x1f'"--remap-path-prefix=$HOME/.cargo=/cargo"
    TMPDIR=$PWD cargo rustc --locked --offline --release --target wasm32-unknown-unknown -- \
        -C linker="$src/tools/rust-lld-wrapper" -C link-args="--import-table --global-base=4096 " \
        -C link-args=build/softfloat.o -C link-args=build/zstddeclib.o \
        --verbose -C target-feature=+bulk-memory -C target-feature=+multivalue -C target-feature=+simd128
    cp build/wasm32-unknown-unknown/release/v86.wasm "$out/$trial.wasm"
done
cd "$out"
cmp a.wasm b.wasm
sha256sum *.wasm
python3 - "$here/cores.json" "$kind" <<'PY'
import hashlib, json, sys
with open(sys.argv[1]) as pins, open('a.wasm','rb') as core:
    if hashlib.file_digest(core,'sha256').hexdigest()!=json.load(pins)[sys.argv[2]]:
        raise SystemExit('Reproduced module differs from reviewed pin')
PY
