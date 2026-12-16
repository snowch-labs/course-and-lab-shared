#!/bin/sh
set -eu
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1700000000 KCONFIG_NOTIMESTAMP=1
make allnoconfig </dev/null
for key in BUSYBOX STATIC ASH ASH_ECHO ASH_TEST FEATURE_SH_MATH MOUNT FEATURE_MOUNT_FLAGS UMOUNT INSMOD LS GREP SORT MKDIR SWITCH_ROOT USLEEP TEST TEST1 ECHO; do
    sed -i "s/^# CONFIG_${key} is not set$/CONFIG_${key}=y/" .config
done
yes '' | make oldconfig
make -j4 V=1 CC="$1/bin/musl-gcc" EXTRA_CFLAGS="-idirafter /usr/include -idirafter /usr/include/x86_64-linux-gnu"
