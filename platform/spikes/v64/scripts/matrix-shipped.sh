#!/bin/bash
# As shipped: unmodified v64 (src/), i440FX, root on the IDE disk (no initrd), 1/2/4/8 cores
cd "$(dirname "$0")/.."
export PATH=$PWD/toolchain/node-v24.17.0-linux-x64/bin:$PATH
for c in 1 2 4 8; do
  echo "== cores $c $(date -u +%T) load $(cut -d' ' -f1-3 /proc/loadavg)"
  timeout 1500 node scripts/boot.mjs --disk-root --cores $c --repeat 3 --out results/shipped-i440fx-${c}c.json \
     --serial-log results/shipped-i440fx-${c}c.serial > results/shipped-i440fx-${c}c.txt 2>&1
  echo "exit $?"
done
