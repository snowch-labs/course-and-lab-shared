# Repeat the small Linux study privately

Run from the shared repository root on Linux x86-64, using private
scratch paths outside Git. Allow 3 GiB beyond the input caches and site.
Keep the raw build, maps, licences and full logs private. There is no
release exporter here.

## Inputs

1. Follow the [Debian study](../debian-startup/REPRODUCE.md) through
   assembly of the direct disk. Set BUILD, DIRECT_BUILD, TRIAL_DISKS,
   SITE, NODE_PATH and CHROMIUM. Use the reviewed rc.3 assembly. For
   the prior init member inventory, if starting from the fresh musl
   build in those instructions, run the two commands below. This does
   not need an old release.

   ```sh
   h=platform/experiments/musl-boot/minimal
   bash "$h/link.sh" "$BUILD"
   python3 -B "$h/audit.py" "$BUILD"
   ```

2. Follow the [signed Debian security input checks](../../distribution/rc3/SECURITY.md).
   Set CACHE to the directory with linux_6.1.195-1.dsc, linux_6.1.195.orig.tar.xz
   and linux_6.1.195-1.debian.tar.xz. The rebuild checks **all three**
   against [the reviewed pins](../../distribution/rc3/security.json) before
   extraction. dpkg-source --no-check skips an individual uploader signature
   check. The trust path here is the signed archive index and exact hashes.
   The script checks the extracted licence texts, Debian patch series,
   copyright and [decoder sample](decoder.sha256).
3. Use Debian GCC 14.2.0-19, binutils 2.44-3, gzip 1.13-1+deb13u1,
   xz-utils 5.8.1-1+deb13u2, bzip2 1.0.8-6 and zstd 1.5.7+dfsg-1.
   [Additional packages](build-tools.sha256) use paths relative to
   https://deb.debian.org/debian/ and trixie InRelease dated 2026-11-21,
   verified with the Debian archive keyring. SHA-256 of main/binary-amd64/Packages.xz
   was be3d7d96a040eda0505c1808cccc67f183bbc05dff0842c50f88e6c396557412.
   Use exact versions from a verified cache if the mirror has advanced.
   Do not replace pins on failure. With the host tools installed normally,
   no path overrides should be needed. For a private dpkg-deb -x prefix,
   put its usr/bin first on PATH, set M4 to its m4, BISON_PKGDATADIR
   to its usr/share/bison and set CPATH and HOSTCFLAGS (-I) for its
   usr/include. Include its usr/lib/x86_64-linux-gnu in LIBRARY_PATH
   and LD_LIBRARY_PATH and ensure libelf.so resolves to host libelf.so.1.
   No host tool is installed in the guest.

## Build

Set OUT to a new absolute scratch directory. Use an executable filesystem.
The script fixes version, time, user and host and performs one clean
compilation followed by compression changes. The Kconfig requests in
configure.sh are subject to dependency resolution. The exact resolved
configuration hashes and boot pins are in [kernels.json](kernels.json).
The collector checks the required devices, boot header and bounds, decodes
the stream, and compares with the concatenation of vmlinux.bin and
vmlinux.relocs. Rebuild rejects any change in a recorded output, decoded
bytes or kernel configuration outside codec selection. For a second build
use a new OUT and compare the six pairs of .config and .bin files with cmp.

```sh
set -eu
umask 077
p=platform/experiments/small-linux
mkdir -m 700 "$OUT"
export TMPDIR="$OUT"
python3 -B -m unittest discover -s "$p"
python3 -B "$p/rebuild.py" "$CACHE" "$OUT" > "$OUT/build.log" 2>&1
unset CPATH LIBRARY_PATH HOSTCFLAGS
cp "$OUT"/check/*.bin "$OUT"/check/*.config "$TRIAL_DISKS/"
python3 -B "$p/helpers.py" "$OUT/helpers" "$BUILD" "$DIRECT_BUILD"
python3 -B "$p/images.py" "$SITE" "$OUT/helpers" "$TRIAL_DISKS"
python3 -B "$p/compress.py" "$TRIAL_DISKS" > "$OUT/compression.csv"
```

The helper script verifies pinned musl inputs, expected link maps, static
linkage, member subsets and dependency paths. Image assembly verifies the
resulting notices, binaries, member sets, original site and disk. It
re-extracts the new LZ4 base disk to compare paths, modes, contents and
links. Measurement checks the final disk, initramfs, kernel and configuration
pins before serving any trial. Keep the original unmodified site.

## Browser and controls

Use Chromium 160.0.8195.19, Playwright 1.66.0, Node 24.22.3 and
Python 3.12.14. Run one browser at a time without competing builds.
Each trial runs on loopback HTTP with the original rc.3 v64 Wasm.
There is no network interception. The launcher binds both profiles to
the new file digests and chunk lists in memory. A host inventory check
takes place outside the learner interval. Browser verification is timed.
Retain failed IDs, errors and partial logs.

```sh
mkdir -m 700 "$OUT/results"
while IFS=, read -r id variant profile rest
do
    case "$id" in id|07) continue ;; esac
    python3 -B "$p/measure.py" "$SITE" "$variant" "$profile" \
      > "$OUT/results/$id.json" 2> "$OUT/results/$id.log" || echo "Failed $id"
done < "$p/results.csv"
python3 -B platform/experiments/debian-startup/report.py "$OUT/results" > "$OUT/new.csv"
python3 -B "$p/measure.py" "$SITE" lz4 accept
```

Round 07 remains a historical observation. The original lzop 1.04 stdin
path adds wall time even with a fixed build epoch. Never accept another
digest for this trial. To probe that behaviour without booting it, use
two separate compression runs on the verified kernel input.

```sh
(
  cd "$OUT/linux/arch/x86/boot/compressed"
  export SOURCE_DATE_EPOCH=1765584000
  for i in 1 2
  do
    cat vmlinux.bin vmlinux.relocs | lzop -9 > "$OUT/test-$i.lzo"
    lzop -dc < "$OUT/test-$i.lzo" | sha256sum
    sleep 2
  done
  sha256sum "$OUT"/test-*.lzo
)
```

The decoded hashes should match the raw pin. The two LZO stream hashes
differed on this host. The launcher rejects LZO. In the original screening
all seven formats ran after individual inspection. Repeat runs use the
same disk, loader and browser logic, with an extra pre-serve recheck of
the stock site inventory after trial 05.

Use `python3 -B "$p/summarize.py" "$OUT/new.csv"` to compute medians,
extrema and paired differences. Keep the measured trial order. The
summary rejects incomplete or reordered comparisons. The original
screening results are excluded from confirmation statistics.
