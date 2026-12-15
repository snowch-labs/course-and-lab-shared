#!/bin/bash
# Run inside a disposable amd64 container with no GitHub credentials.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1 GIT_OPTIONAL_LOCKS=0
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl git jq build-essential python3 python-is-python3 \
  dpkg-dev debian-archive-keyring sqv xz-utils openjdk-21-jre-headless libxml2 libedit2 \
  libffi8 liblzo2-2 liblz4-1 libxxhash0 libzstd1 zlib1g liblzma5 pkg-config patch bzip2 file
mkdir /tools /work
cd /tools
download() { curl -fsSL --proto '=https' --retry 4 "$1" -o "$2"; }
for package in clang-18 libclang-common-18-dev libclang-cpp18 libclang1-18 libllvm18 lld-18; do
  case "$package" in
    clang-18|libclang-common-18-dev|lld-18) section=universe ;;
    *) section=main ;;
  esac
  download "https://archive.ubuntu.com/ubuntu/pool/$section/l/llvm-toolchain-18/${package}_18.1.3-1ubuntu1_amd64.deb" "$package.deb"
done
download https://deb.debian.org/debian/pool/main/s/squashfs-tools/squashfs-tools_4.6.1-1_amd64.deb sq.deb
sha256sum -c /ci/tools.sha256
for package in *.deb; do dpkg-deb -x "$package" /tools; done
download https://static.rust-lang.org/rustup/archive/1.29.3/x86_64-unknown-linux-gnu/rustup-init rustup-init
download https://nodejs.org/dist/v24.17.0/node-v24.17.0-linux-x64.tar.xz node.tar.xz
sha256sum -c - <<'HASHES'
b1c8cb14e30889e7e2999e6b69e62d9e9b9ffc0f4df8180564d306d9680e6c55  rustup-init
ab343a1b747c7cbf3630dfd7dbf818c5423fab2eb4f5ad1afc896f6bd121a917  node.tar.xz
HASHES
chmod +x rustup-init
./rustup-init -y --no-modify-path --default-toolchain 1.97.0 --profile minimal --component rust-docs --target wasm32-unknown-unknown
tar xf node.tar.xz
export PATH="/tools/node-v24.17.0-linux-x64/bin:$HOME/.cargo/bin:$PATH"
cp /ci/package*.json .
npm ci --ignore-scripts --no-audit --no-fund
node_modules/.bin/playwright-core install --with-deps chromium
export NODE_PATH=/tools/node_modules
export PATH="/tools/usr/lib/llvm-18/bin:/tools/usr/bin:$PATH"
export LD_LIBRARY_PATH=/tools/usr/lib/x86_64-linux-gnu
# Maven Central rate-limits shared runner addresses. Route this single
# download through Google's mirror and keep the audited builder's SHA check.
curl() {
  local url
  local -a args=()
  for url in "$@"; do
    case "$url" in
      https://repo1.maven.org/maven2/com/google/javascript/closure-compiler/*)
        url="https://maven-central.storage-download.googleapis.com/${url#https://repo1.maven.org/}" ;;
    esac
    args+=("$url")
  done
  command curl "${args[@]}"
}
export -f curl
git config --global --add safe.directory /source
cd /source
python3 /ci/inputs.py /work
export REVIEW=/work/review GUEST_CACHE=/work/guest C_CACHE=/work/cache INDEX_DIR=/work/index OUT=/out/candidate
bash /ci/verify.sh
chmod 755 "$OUT"
chmod 644 "$OUT"/*.tar "$OUT/SHA256SUMS"
