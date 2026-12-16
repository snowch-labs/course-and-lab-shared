#!/bin/bash
# Invoke only from rebuild.py inside the verified, fresh Debian sysroot.
set -eu
x=$PWD
export LD_LIBRARY_PATH="$x/usr/lib/x86_64-linux-gnu"
export PATH="$x/usr/bin:$PATH"
if [[ $1 == tini-static ]]; then
  sed -e 's/@tini_VERSION_MAJOR@/0/' -e 's/@tini_VERSION_MINOR@/19/' \
      -e 's/@tini_VERSION_PATCH@/0/' -e 's/@tini_VERSION_GIT@//' \
      source/src/tiniConfig.h.in >tiniConfig.h
flags=(--sysroot="$x" -B"$x/usr/bin/" -B"$x/usr/lib/x86_64-linux-gnu/" -O2 -g -fstack-protector-strong -Wformat -Werror=format-security -Wall -pedantic -D_FORTIFY_SOURCE=2 -std=gnu99 -Werror -Wextra -Wall -pedantic-errors -O2 -fstack-protector --param=ssp-buffer-size=4 -Wformat)
gcc-12 "${flags[@]}" -I. -c "$x/source/src/tini.c" -MD -MF tini.d -o tini.o
gcc-12 "${flags[@]}" -Wl,-z,relro -Wl,-z,now -Wl,-Bsymbolic-functions -Wl,-z,relro -Wl,-s -Wl,--no-export-dynamic -static tini.o -Wl,-Map=map -o rebuilt
strip --remove-section=.comment --remove-section=.note rebuilt
  exit 0
fi
cat >"$x/usr/bin/gcc" <<EOF
#!/bin/bash
exec "$x/usr/bin/gcc-12" --sysroot="$x" -B"$x/usr/bin/" -B"$x/usr/lib/x86_64-linux-gnu/" "\$@"
EOF
chmod 700 "$x/usr/bin/gcc"
ln -sf gcc "$x/usr/bin/cc"
cd source
export KCONFIG_NOTIMESTAMP=1 SOURCE_DATE_EPOCH=1704067200
mkdir -p b/static
cat debian/config/os/linux debian/config/pkg/static >b/static/.config
yes '' | make HOSTCC='gcc -static' -C b/static -f "$PWD/Makefile" KBUILD_SRC="$PWD" silentoldconfig
diff -u debian/config/pkg/static b/static/.config
cflags="-g -ffile-prefix-map=$PWD=. -fstack-protector-strong -Wformat -Werror=format-security"
# Map the local sysroot to the original system include paths in debug information.
if [[ ${3:-} == historical ]]; then
  cflags="-fdebug-prefix-map=$x= $cflags"
  export CFLAGS="$cflags" CPPFLAGS="-Wdate-time -D_FORTIFY_SOURCE=2"
fi
make HOSTCC='gcc -static' -j3 -C b/static all SKIP_STRIP=y BB_EXTRA_VERSION='Debian 1:1.35.0-4+deb12u1+b1' CONFIG_EXTRA_CFLAGS="$cflags -Wdate-time -D_FORTIFY_SOURCE=2" CONFIG_EXTRA_LDFLAGS="$cflags -Wl,-z,relro -Wl,-z,now"
cd b/static
if [[ ${3:-} == historical ]]; then
  # Recreate Debian's detached symbols. Derive the link filename from our own build ID.
  cp busybox_unstripped "$x/linked"
  "$x/usr/bin/dwz" "$x/linked"
  id=$(readelf -n "$x/linked" | awk '/Build ID:/ {print $3}')
  [[ $id =~ ^[0-9a-f]{40}$ ]]
  debug="$x/${id:2}.debug"
  objcopy --only-keep-debug --compress-debug-sections "$x/linked" "$debug"
  strip --remove-section=.comment --remove-section=.note -o "$x/rebuilt" "$x/linked"
  objcopy --add-gnu-debuglink="$debug" "$x/rebuilt"
else
  strip --remove-section=.comment --remove-section=.note -o "$x/rebuilt" busybox
fi
cp busybox_unstripped.map "$x/map"
cd "$x"
objcopy -R .gnu_debuglink -R .note.gnu.build-id "$2" original.compare
objcopy -R .gnu_debuglink -R .note.gnu.build-id rebuilt rebuilt.compare
