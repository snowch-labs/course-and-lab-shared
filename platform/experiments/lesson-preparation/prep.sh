# SPDX-License-Identifier: MIT
# Only operates inside a disposable private guest.
set -euo pipefail
export LC_ALL=C GCC_COLORS=
src=native/examples/building-libraries-6
lib=native/libraries/sample
work=/tmp/prepared-38
stage=$work/stage
export PKG_CONFIG_PATH=$stage/usr/lib/pkgconfig
export PKG_CONFIG_LIBDIR=$PKG_CONFIG_PATH
strict=(-std=c17 -Wall -Wextra -Wpedantic -Werror -O2 -g)
case "$1" in
  inputs)
    sha256sum "$lib"/{Makefile,exports.txt} "$src"/{sample,version}.{c,h} /mnt/host/course.tar /tmp/prep.sh | sha256sum
    ;;
  build)
    rm -rf "$work"
    mkdir "$work"
    timeout 60 make -s -f "$lib/Makefile" SRC="$src" BUILD="$work/objects" CC=gcc AR=gcc-ar CFLAGS="-Werror -O2 -g" DESTDIR="$stage" PREFIX=/usr install
    symbols=$(timeout 60 gcc-nm -D --defined-only "$stage/usr/lib/libsample.so.1.0.0")
    found=()
    while read -r address kind symbol; do found+=("${symbol%%@*}"); done <<< "$symbols"
    [[ "${found[*]}" = 'sample_abi_version sample_create sample_free sample_get sample_set' ]] || { echo 'unexpected exports'; exit 1; }
    [[ $(timeout 60 pkg-config --modversion sample) = 1.0.0 ]] || { echo 'pkg-config version'; exit 1; }
    ;;
  verify)
    sha256sum "$stage"/usr/include/{sample,version}.h "$stage"/usr/lib/libsample.{so,so.1,so.1.0.0,a} "$stage"/usr/lib/pkgconfig/sample.pc | sha256sum
    ;;
  run)
    # A separate consumer directory prevents local headers masking staging errors.
    dir=$(mktemp -d)
    trap 'rm -rf "$dir"' EXIT
    timeout 60 gcc "${strict[@]}" -I "$src" -c "$src/main.c" -o "$dir/caller.o"
    inc=$(timeout 60 pkg-config --cflags sample)
    libs=$(timeout 60 pkg-config --libs sample)
    read -r -a headers <<< "$inc"
    read -r -a link <<< "$libs"
    cp "$src/main.c" "$dir/consumer.c"
    timeout 60 gcc "${strict[@]}" "${headers[@]}" "$dir/consumer.c" "${link[@]}" "-Wl,-rpath,$stage/usr/lib" -o "$dir/client"
    timeout 60 "$dir/client" || { status=$?; echo "exit status $status"; exit "$status"; }
    ;;
  *) exit 2;;
esac
