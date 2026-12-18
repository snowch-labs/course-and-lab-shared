# Repeat the private comparison

Use an x86-64 Linux host with a private scratch directory outside Git. This
test exercises one C program. A trial directory lacks distribution materials.
Never serve one on a public interface, publish it or use it for learner work.
Run with trusted inputs and a fresh browser, away from sensitive local services.

## Tools and inputs

- Tested with Python 3.12.14, Node 24.22.3, Playwright 1.66.0 and Chromium
  160.0.8195.19. Use the [pinned tools](../../distribution/ci/) and set
  CHROMIUM to the executable and NODE_PATH to the directory of packages.
  Keep browser profiles and scratch data private.
- Set SITE to the site directory of a verified, security-refreshed
  [rc.3 assembly](../../distribution/rc3/RESULTS.md). Its parent must contain
  the original SHA256SUMS with digest
  `6c8255b28262e4a28185d858228c436333e92273642d0e60b6aeb0cb695f9c89`.
  Retain matching sources. This is a private prerequisite.
- Use Debian squashfs-tools 1:4.6.1-1 amd64. The package used here had
  SHA-256 `0e185122f5858132bbc709e26228ba28cf7f0c41f6ed26e3f55f518f2a53b59d`.
  Staging also checks the executable. Use a single filesystem for the
  extracted package tree and the output images, since staging uses hard
  links in temporary directories and leaves the inputs unchanged.
- Follow the [init notes](init/README.md) for the musl toolchain input
  directory INPUTS. The [package notes](alpine/README.md) explain the
  authenticated Alpine inputs. Prefer a retained cache and signed index if
  available. A rolling mirror can lose an old version. Stop on pin failure.

## Assemble

Run from the checkout root in Bash with WORK set to a new private folder.
Use a separate WORK for each repeat build. Preserve both output inventories.

```sh
set -eu
umask 077
p=platform/experiments/linux-compare
mkdir -m 700 "$WORK"
export TMPDIR="$WORK"
python3 -B -m unittest discover -s "$p"
python3 -B "$p/alpine/fetch.py" "$WORK/apk"
bash "$p/init/build.sh" "$INPUTS" "$SITE" "$WORK/init"
for spec in alpine-768 musl-768 alpine-256 musl-256 alpine-bash-768
do
    python3 -B "$p/stage.py" "$SITE" "$WORK/init/boot.cpio" "$WORK/apk/root" \
        "$WORK/$spec" "${spec%-*}" "${spec##*-}"
done
```

Both images are unpartitioned LZ4 SquashFS disks. Staging pins the full
disk digest, splits the image into 262,144-byte chunks and generates a
manifest referring to the shared firmware, kernel and custom boot archive.
The modified loader binds the private version and manifest hash and selects
one shell. [Profile hashes](profiles.json) bind the precise loader and
manifest to each variant. The original runtime verifies assets and blocks
as it consumes them. The Debian 256 MiB sensitivity probe serves a separately
hashed in-memory loader with one RAM constant changed. It reads the stock
site without writing it. The Debian 768 MiB arm uses the original loader.

## Run

Use one browser at a time. IDs match the eligible runs. The results
[discussion](METHOD.md) accounts for the four excluded pilots, including j2
and j3. The JSLinux reference opens the public URL with
its default network settings. Do not enter credentials or send course files.
No emulator files are extracted from this service. All local HTTP servers
bind only to loopback. Start from the same shell with WORK, SITE and p set.

```sh
mkdir "$WORK/results"
failures=0
run_trial() {
    name=$1
    kind=$2
    ram=$3
    input="$WORK/$kind-$ram"
    if [ "$kind" = debian ]; then input=$SITE; fi
    if timeout 235 python3 -B "$p/run.py" "$input" "$kind" "$ram" \
        >"$WORK/results/$name.partial" 2>"$WORK/results/$name.log"
    then
        mv "$WORK/results/$name.partial" "$WORK/results/$name.json"
    else
        failures=$((failures+1))
        echo "Inspect $name"
    fi
}
run_trial a2 alpine 768
run_trial m1 musl 768
run_trial d1 debian 768
run_trial d2 debian 768
run_trial m2 musl 768
run_trial a3 alpine 768
run_trial j4 jslinux 256
run_trial m3 musl 768
run_trial a4 alpine 768
run_trial j5 jslinux 256
run_trial d3 debian 768
run_trial a5 alpine 256
run_trial m4 musl 256
run_trial ab1 alpine-bash 768
run_trial j6 jslinux 256
run_trial d4 debian 256
test "$failures" -eq 0
python3 -B "$p/report.py" "$WORK"/results/{a2,m1,d1,d2,m2,a3,j4,m3,a4,j5,d3,a5,m4,ab1,j6,d4}.json > "$WORK/results.csv"
python3 -B "$p/report.py" "$WORK/results.csv"
```

Preserve partial logs and failed records separately. The report rejects
incomplete measurements and changed live guest labels. Document every
exclusion. A timeout, unexpected exit or missing output warrants inspection.
The pinned private build can be rechecked. The live reference may change
independently or stop working and timings will vary.
