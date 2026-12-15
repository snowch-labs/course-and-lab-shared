#!/bin/bash
# Build the patched v64 emulator: fetch v64 at the commit manifest.json pins,
# check HEAD, apply patches/ in order, build the release library and core,
# and collect the outputs with their checksums.
#
#   ./build.sh WORKDIR
#
# WORKDIR (outside the repository; it gets about 2.5 GB):
#   WORKDIR/v64/        the checkout, patched (git am: one commit per patch)
#   WORKDIR/toolchain/  Node.js, downloaded and checked against its sha256
#   WORKDIR/out/        libv86.mjs, v86.wasm, the device plug-ins the machine
#                       uses (v86-ne2k.js, v86-e1000.js: network cards;
#                       v86-bochs-vga.js: a display, if one is wanted),
#                       seabios.bin, vgabios.bin, LICENSE files, SHA256SUMS,
#                       toolchain.txt
# Then: node scripts/check.mjs WORKDIR (fails on any drift from manifest.json).
#
# Pinned and checked here: the v64 commit, the patches (sha256), Node.js
# (tarball sha256), the Closure Compiler jar (sha256), the Rust toolchain,
# clang/lld and Java versions (checked, not installed: see README "Toolchain").
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
work=${1:?usage: build.sh WORKDIR}
mkdir -p "$work"
work=$(cd "$work" && pwd)
case "$work/" in "$here"/*) echo "build.sh: WORKDIR must be outside the component" >&2; exit 2 ;; esac

pin() { node -e 'const m = require(process.argv[1]); console.log(process.argv[2].split(".").reduce((o, k) => o[k], m))' "$here/manifest.json" "$1"; }
fail() { echo "build.sh: $*" >&2; exit 1; }
sha() { sha256sum "$1" | cut -d' ' -f1; }

# --- toolchain -------------------------------------------------------------
node_version=$(pin toolchain.node.version)
node_dir=$work/toolchain/node-v$node_version-linux-x64
if [ ! -x "$node_dir/bin/node" ]; then
    mkdir -p "$work/toolchain"
    tarball=$work/toolchain/node-v$node_version-linux-x64.tar.xz
    curl -fsSL --retry 3 -o "$tarball" "$(pin toolchain.node.url)"
    [ "$(sha "$tarball")" = "$(pin toolchain.node.sha256)" ] || fail "Node.js tarball: sha256 mismatch"
    tar -xJf "$tarball" -C "$work/toolchain"
fi
export PATH=$node_dir/bin:$HOME/.cargo/bin:$PATH
[ "$(node --version)" = "v$node_version" ] || fail "node: $(node --version), want v$node_version"
rustc_version=$(rustc --version)
case "$rustc_version" in "rustc $(pin toolchain.rust.version) "*) ;; *) fail "rustc: $rustc_version, want $(pin toolchain.rust.version)" ;; esac
rustup target list --installed 2>/dev/null | grep -qx wasm32-unknown-unknown || fail "rust: the wasm32-unknown-unknown target is not installed"
clang_version=$(clang --version | head -1)
[ "$clang_version" = "$(pin toolchain.clang.version)" ] || fail "clang: $clang_version, want $(pin toolchain.clang.version)"
java_version=$(java -version 2>&1 | grep -m1 'version' || true)
case "$java_version" in *"\"$(pin toolchain.java.major)."*) ;; *) fail "java: $java_version, want major version $(pin toolchain.java.major)" ;; esac
command -v wasm-opt > /dev/null && fail "wasm-opt is on PATH: the Makefile would run it, the pinned outputs are built without it"

# --- source ----------------------------------------------------------------
repository=$(pin upstream.repository)
commit=$(pin upstream.commit)
src=$work/v64
if [ ! -d "$src/.git" ]; then
    git init -q "$src"
    git -C "$src" fetch -q --depth 1 "$repository" "$commit"
    git -C "$src" checkout -q --detach FETCH_HEAD
fi
[ "$(git -C "$src" rev-parse HEAD)" = "$commit" ] || fail "the checkout is at $(git -C "$src" rev-parse HEAD), want $commit (use an empty WORKDIR)"
[ -z "$(git -C "$src" status --porcelain)" ] || fail "the checkout has changes (use an empty WORKDIR)"
for patch in "$here"/patches/*.patch; do
    want=$(node -e 'const m = require(process.argv[1]); console.log(m.patches[process.argv[2]] || "")' "$here/manifest.json" "$(basename "$patch")")
    [ "$(sha "$patch")" = "$want" ] || fail "$(basename "$patch"): not the patch manifest.json lists"
done
GIT_COMMITTER_NAME=build GIT_COMMITTER_EMAIL=build@localhost GIT_COMMITTER_DATE="2026-12-13T00:00:00Z" \
    git -C "$src" -c user.name=build -c user.email=build@localhost am -q --committer-date-is-author-date "$here"/patches/*.patch

# the Closure Compiler the Makefile would download unchecked
mkdir -p "$src/closure-compiler"
curl -fsSL --retry 3 -o "$src/closure-compiler/compiler.jar" "$(pin toolchain.closure.url)"
[ "$(sha "$src/closure-compiler/compiler.jar")" = "$(pin toolchain.closure.sha256)" ] || fail "Closure Compiler jar: sha256 mismatch"

# --- build -----------------------------------------------------------------
# (the source paths stay out of the wasm: it is the same wherever WORKDIR is)
export CARGO_ENCODED_RUSTFLAGS="--remap-path-prefix=$src=/v64"$'\x1f'"--remap-path-prefix=$HOME/.cargo=/cargo"
export SOURCE_DATE_EPOCH=1765584000
make -C "$src" build/libv86.mjs build/v86.wasm

# --- outputs ---------------------------------------------------------------
out=$work/out
rm -rf "$out" && mkdir -p "$out"
# (libv86.mjs loads a device's plug-in from beside itself when the machine
# has that device: the network card always, the display unless "none")
outputs="libv86.mjs v86.wasm v86-ne2k.js v86-e1000.js v86-bochs-vga.js seabios.bin vgabios.bin"
cp "$src"/build/{libv86.mjs,v86.wasm,v86-ne2k.js,v86-e1000.js,v86-bochs-vga.js} "$src/bios/seabios.bin" "$src/bios/vgabios.bin" "$out/"
cp "$src/LICENSE" "$out/LICENSE"
cp "$src/LICENSE.MIT" "$out/LICENSE.MIT"
cp "$src/bios/COPYING.LESSER" "$out/COPYING.LESSER"
{
    echo "v64 $commit + $(ls "$here"/patches/*.patch | wc -l) patches"
    echo "node $(node --version)"
    echo "$rustc_version"
    echo "$clang_version"
    echo "$java_version"
    echo "make $(make --version | head -1)"
} > "$out/toolchain.txt"
(cd "$out" && sha256sum $outputs > SHA256SUMS && cat SHA256SUMS)
