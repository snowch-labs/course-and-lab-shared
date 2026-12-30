# Runs inside debian:bookworm, started by build.sh, in two steps. /t is this tool (read-only),
# /m the course's manuals directory (its pages.json and packages.lock), /o the output directory.
#   stage.sh fetch   (with the network) downloads every pinned input and checks its SHA-256
#   stage.sh render  (with no network) checks the pinned files again, then runs render.py
# With no step named it does both, in one container.
set -eu
T=/t; M=/m; O=/o; W=$O/work; C=$O/cache
STEP=${1:-all}
export DEBIAN_FRONTEND=noninteractive MANUALS=$M MANUALS_OUT=$O
lock() { grep "^$1 " $M/packages.lock || true; }
# apt's index lists only the newest version of a package in each suite. When it no longer lists a
# pinned version, fetch_pinned.py takes the pinned file from Debian's pool or snapshot.debian.org,
# and keeps it only if it has the pinned SHA-256 (a .dsc's other files: the SHA-256 the .dsc lists).
pinned() { echo "stage.sh: apt has no $2 $3: fetching the pinned file by URL" >&2; python3 $T/fetch_pinned.py "$@"; }
if [ "$STEP" != render ]; then
if [ -s /etc/manuals-ca.crt ]; then
  # build.sh gave a CA bundle (an HTTPS proxy's). Keep it where apt and git read it, and where
  # update-ca-certificates finds it again if a package installs ca-certificates.
  mkdir -p /etc/ssl/certs /usr/local/share/ca-certificates
  cp /etc/manuals-ca.crt /etc/ssl/certs/ca-certificates.crt
  cp /etc/manuals-ca.crt /usr/local/share/ca-certificates/manuals-proxy.crt
else
  # No CA bundle mounted (build.sh mounts the proxy's): install Debian's over plain HTTP first.
  # apt checks every index against the archive's signed Release file either way.
  apt-get update -qq && apt-get install -y -qq --no-install-recommends ca-certificates >/dev/null
fi
sed -i "s#http://#https://#g" /etc/apt/sources.list.d/debian.sources
sed -i "s#^Types: deb\$#Types: deb deb-src#" /etc/apt/sources.list.d/debian.sources
apt-get update -qq
apt-get install -y -qq --no-install-recommends python3 dpkg-dev xz-utils >/dev/null
rm -rf "$W"; mkdir -p "$W/deb" "$W/x" "$W/src" "$W/git" "$W/tools" "$C"

# Converters. A tool line pins one exactly: the .deb is downloaded, its SHA-256 checked, and
# that file installed. Without one, the archive's current version is installed.
cd "$W/tools"
lock tool | while read k p v s; do
  apt-get download -qq "$p=$v" || pinned deb "$p" "$v" "$s"
  f=$(ls ${p}_*.deb); echo "$s  $f" | sha256sum -c --quiet
done
if ls ./*.deb >/dev/null 2>&1; then apt-get install -y -qq --no-install-recommends ./*.deb >/dev/null; fi
need="mandoc python3-docutils"
python3 $T/render.py needs-asciidoctor >/dev/null && need="$need ruby-asciidoctor"
# A converter without a tool line is installed at the archive's current version: say so.
for t in $(python3 $T/render.py converter-tools); do
  [ -n "$(lock tool | awk -v t="$t" '$2 == t')" ] || echo "stage.sh: $t is not pinned (no tool line): UPDATE_LOCK=1 pins it" >&2
done
[ -n "$(lock git)" ] && need="$need git"
python3 $T/render.py needs-node >/dev/null && need="$need nodejs"
[ -n "$(python3 $T/render.py sphinx-builds)" ] && need="$need python3-venv"
for p in $need; do dpkg -s $p >/dev/null 2>&1 || apt-get install -y -qq --no-install-recommends $p >/dev/null; done

if [ "${UPDATE_LOCK:-0}" = 1 ]; then
  python3 $T/render.py update-lock-debian
fi

# Binary packages that a manual page is read from: download the pinned version, check its sha256.
cd "$W/deb"
bins=$(python3 $T/render.py bins)
lock bin | while read k p v s; do
  echo "$bins" | grep -qx "$p" || continue
  apt-get download -qq "$p=$v" || pinned deb "$p" "$v" "$s"
  f=$(ls ${p}_*.deb); echo "$s  $f" | sha256sum -c --quiet
  mkdir -p "$W/x/$p"; dpkg-deb -x "$f" "$W/x/$p"
done
# Source packages: the corresponding source of every page (apt checks the .dsc against the signed
# Sources index). A large one (pages.json "partial_sources", default linux) is kept in a cache, and
# only the files the set reads are taken from it; the build stops if a Debian patch touches one.
cd "$W/src"
partial=$(python3 $T/render.py partial-sources)
lock src | while read k p v s; do
  nv=$(echo $v | sed 's/^[0-9]*://')
  if echo "$partial" | grep -qx "$p"; then
    (cd "$C" && { ls ${p}_$nv.dsc >/dev/null 2>&1 || apt-get source -qq --download-only "$p=$v" || pinned src "$p" "$v" "$s"; })
    echo "$s  $C/${p}_$nv.dsc" | sha256sum -c --quiet
    # apt checked the files when it downloaded them; on a cache hit, check them against the .dsc
    python3 $T/render.py verify-dsc "$C/${p}_$nv.dsc"
    up=${nv%-*}; orig=$(ls "$C"/${p}_$up.orig.tar.* | head -1)
    top=$(tar -tf "$orig" | head -1 | cut -d/ -f1)
    files=$(python3 $T/render.py plan-files "$p" | grep -v '^debian/' || true)
    mkdir -p "$p"; tar -xf "$orig" -C "$p" --strip-components=1 $(for f in $files; do echo "$top/$f"; done)
    tar -xf "$C/${p}_$nv.debian.tar."* -C "$p" debian/copyright debian/patches
    for f in $files; do
      if grep -rlF "$f" "$p/debian/patches" >/dev/null; then echo "a Debian patch touches $f: apply it" >&2; exit 1; fi
    done
    rm -rf "$p/debian/patches"
    continue
  fi
  apt-get source -qq --download-only "$p=$v" 2>/dev/null || pinned src "$p" "$v" "$s"
  echo "$s  ${p}_$nv.dsc" | sha256sum -c --quiet
  dpkg-source -q -x "${p}_$nv.dsc" "$p" >/dev/null 2>&1
done
# Git repositories: fetch the pinned commit, check its id, then the SHA-256 of every file line.
cd "$W/git"
lock git | while read k name commit url; do
  git init -q "$name"
  case "$url" in https://*) ;; *) echo "$name: the git URL must be https://" >&2; exit 1;; esac
  git -C "$name" fetch -q --depth 1 -- "$url" "$commit"
  git -C "$name" -c advice.detachedHead=false checkout -q FETCH_HEAD
  [ "$(git -C "$name" rev-parse HEAD)" = "$commit" ] || { echo "$name: fetched $(git -C "$name" rev-parse HEAD), not $commit" >&2; exit 1; }
done
# Diagram tools: the npm tarballs the lock pins, each checked against its SHA-256 and unpacked
# into $W/node/node_modules without npm (so no install script runs).
if [ -n "$(lock npm)" ]; then
  MANUALS_NODE_MODULES=$W/node/node_modules python3 $T/render.py fetch-npm
fi
# Sphinx builds: one virtual environment each, with exactly the pinned wheels (pip checks each
# SHA-256 and installs nothing else). A build that names a Python version gets it from uv, itself
# pinned; uv checks each Python it downloads against the SHA-256 that its release carries.
export PIP_CERT=/etc/ssl/certs/ca-certificates.crt PIP_DISABLE_PIP_VERSION_CHECK=1
export UV_NATIVE_TLS=1 UV_PYTHON_INSTALL_DIR="$W/python" UV_NO_CONFIG=1
builds=$(python3 $T/render.py sphinx-builds)
if [ -n "$builds" ] && echo "$builds" | awk '$2 != "-"' | grep -q .; then
  python3 -m venv "$W/uv"
  [ "${UPDATE_LOCK:-0}" = 1 ] && python3 $T/render.py update-lock-uv
  python3 $T/render.py pip-requirements _uv > "$W/uv.txt"
  "$W/uv/bin/pip" install -q --no-deps --only-binary :all: --require-hashes -r "$W/uv.txt"
fi
echo "$builds" | while read -r b py; do
  [ -n "$b" ] || continue
  if [ "$py" = - ]; then
    python3 -m venv "$W/venv/$b"
  else
    "$W/uv/bin/uv" python install -q "$py"
    "$("$W/uv/bin/uv" python find --managed-python --no-project "$py")" -m venv "$W/venv/$b"
  fi
done
[ -n "$builds" ] && [ "${UPDATE_LOCK:-0}" = 1 ] && python3 $T/render.py update-lock-pip
echo "$builds" | while read -r b py; do
  [ -n "$b" ] || continue
  python3 $T/render.py pip-requirements "$b" > "$W/venv/$b.txt"
  "$W/venv/$b/bin/pip" install -q --no-deps --only-binary :all: --require-hashes -r "$W/venv/$b.txt"
done
fi
[ "$STEP" = fetch ] && exit 0

# Render: no network from here on (build.sh runs this step with --network none), so nothing a
# page is made of can come from outside the pinned inputs.
export PIP_NO_INDEX=1 UV_OFFLINE=1 MANUALS_NODE_MODULES=$W/node/node_modules
if [ "${UPDATE_LOCK:-0}" = 1 ]; then
  python3 $T/render.py update-lock-git
fi
cd "$W/git"
lock file | while read k path commit s; do
  echo "$s  $path" | sha256sum -c --quiet
done
cd $M && python3 $T/render.py
# The text of every man and document page, converted again from its committed source with the
# same pinned converters, must be the page's text exactly (Sphinx pages: their stored digest).
# build.sh checks the set again on the host, with the guest's package list.
python3 $T/check.py "$O" --course "$M" --reconvert --no-guest
chown -R "${HOST_UID:-0}:${HOST_GID:-0}" "$O" 2>/dev/null || true
[ "${UPDATE_LOCK:-0}" = 1 ] && chown "${HOST_UID:-0}:${HOST_GID:-0}" "$M/packages.lock" 2>/dev/null || true
