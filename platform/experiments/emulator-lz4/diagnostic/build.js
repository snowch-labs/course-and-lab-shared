// SPDX-License-Identifier: MIT
await vm.create_file('/probe.c',new TextEncoder().encode(PROBE_SOURCE));
await command('export LC_ALL=C SOURCE_DATE_EPOCH=1 && gcc -std=c11 -Wall -Wextra -Werror -O2 -Wl,--build-id=none /mnt/host/probe.c -o probe && cat probe > /mnt/host/probe.bin && sync',/EXIT=0/);
const file=await vm.read_file('/probe.bin');
if(!file.length || file.length>50000)throw Error('Unexpected helper length');
diagnosis.binary=btoa(String.fromCharCode(...file));
