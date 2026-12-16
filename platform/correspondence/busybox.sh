#!/bin/bash
# Relink the Debian static BusyBox configuration in private scratch.
set -eu
work=$(realpath "$1")
sources=$(realpath "$2")
headers=$(realpath "$3")
echo "74a9d4063a3f3a6d1851b0d7fb894b5612a5ec2f10cae48a7733ba9ab2e2dfe1  $headers" | sha256sum -c -
python3 -B - "$work" <<'PY'
from history import *
root = Path(sys.argv[1])
entry = json.loads(Path('dev.json').read_text())['u14']
verify((root/Path(entry['url']).name).read_bytes(),entry['sha256'])
PY
dir=$(mktemp -d "$work/busy.XXXXXX")
cd "$dir"
dpkg-deb -x "$work/libc6-dev_2.36-9+deb12u14_amd64.deb" lib14
dpkg-deb -x "$headers" lib14
dpkg-source --no-check -x "$sources/busybox_1.35.0-4+deb12u1.dsc" src
cat >cc14 <<'CC'
#!/bin/bash
root=$(dirname "$0")/lib14
lib="$root/usr/lib/x86_64-linux-gnu"
exec gcc --sysroot="$root" -B"$lib/" -L"$lib" -std=gnu11 "$@"
CC
chmod 700 cc14
cd src
export KCONFIG_NOTIMESTAMP=1 SOURCE_DATE_EPOCH=1704067200
cat debian/config/os/linux debian/config/pkg/static >.config
yes '' | make oldconfig
grep -qx 'CONFIG_STATIC=y' .config
make -j1 CC="$dir/cc14" HOSTCC=gcc busybox
grep -F "$dir/lib14/usr/lib/x86_64-linux-gnu/libc.a(" busybox_unstripped.map >/dev/null
./busybox echo rebuilt
sha256sum busybox
