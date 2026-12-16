# Shell compatibility and startup trials

See [measured results](RESULTS.md) in the repository for the paired trials.

Use the [private build instructions](../README.md) first. The learner's
interactive console runs Bash. Tools invoking /bin/sh or sh still use dash.
Up Arrow recalls commands within one shell, Tab completes paths and Ctrl+C
interrupts a foreground command. History files are disabled on login.
The command agent has its own serial port. Shell state is not persistent
across a reset. This covers guest serial input in Chromium. Mobile keyboard
handling and a full course terminal UI need separate testing.

## Compatibility sample

| Reference inspected read-only | Commands and checks |
|---|---|
| Shared v64 setup, agent and browser checks | Shell scripts, mount, ip, grep, sed, awk, diff, tar, gzip, stty, base64, setsid, unshare, timeout recovery and restart |
| C Foundry migration f229833, integration/v64/start.sh and setup.sh | Transfer an original support archive and course archive with virtio-9p. Extract with tar xf and tar xzf -C, run sh, chmod and cp -R, and use Python without site packages. |
| C Foundry 280c413, Makefile, native/libraries/sample/Makefile, tools/check_examples.py and tools/check_building_libraries.py | Build a small independent C fixture. Check compiler diagnostics and the availability and behaviour of make, cc, gcc, ar, nm, ln, pkg-config, static and dynamic linking. |
| Systems Performance Lab 8024f1d, site/workload/capture.py | Exercise the C11 pthread compiler flags and check perf availability. This is not a native profiling environment. Avoid interpreting emulation timings as hardware counters. |

The confirmed overlap with the original [62 missing base names](../unavailable.txt)
is ar in the C library exercises. C development already includes binutils ar.
No compatibility alias was needed. This sample does not establish coverage of
every lab. In particular, drill does not implement nslookup syntax, iproute2
does not directly implement legacy route and arp syntax, and nano is available
only in C development. Validate exact commands before migrating a course.
The fixture contains no course materials.

## Paired measurements

Prepare the baseline in a separate worktree at e1eddbe using the verify.sh
at that revision. Prepare the candidate with this revision. Supply absolute
paths to disk1/web from each verified build, an unused directory outside
the checkout and the same NODE_PATH and CHROMIUM as for verification.

```sh
cd platform/experiments/musl-boot/debian/ux
bash compare.sh "$DASH_SITE" "$BASH_SITE" "$RUNS"
python3 -B summarize.py "$RUNS" > "$RUNS/data.json"
python3 -B summarize.py "$RUNS/data.json"
```

Five rounds each start two independent Chromium processes at approximately
the same time. The variants compete for CPU. Each has its own loopback
origin. Use these trials to measure relative cost under load. For individual
latency, run one server and one browser at a time. For example, run
`python3 serve.py 8522 "$BASH_SITE"` and in another shell run
`node bench.cjs http://127.0.0.1:8522/ base edit`. Only serve private test
directories on loopback. Each origin must serve one immutable tree.

A cold trial starts in a fresh browser context. Warm opens a new page
in the same context immediately afterwards. Browser HTTP and code caches
may remain. Each page creates a new guest, RAM, overlay, loader and disk
cache. The operating system file cache is not flushed. Service workers are
blocked. The HTTP server allows an hour of immutable caching. All loader
hashes are checked, including on cache hits. No snapshots or interception.

All times except launch and repeat are elapsed milliseconds from immediately
before loader import, including manifest and emulator setup. Browser launch
is measured separately. Page creation and navigation to the empty test
page are excluded. VM return is the bootProfile promise resolution. Serial
is the first byte on ttyS0. Prompt counts the first shell prompt and ready
requires a successful /run/lab/sysinit check. Agent records AGENT-READY on
ttyS1. First program includes shell startup, the ready check, writing a tiny
C file, compiling and executing it with exit status zero. Repeat recompiles
and executes the same program. No course workspace is installed in these
timings. The compatibility fixture runs separately.

The network pairs contain Resource Timing transferSize in bytes including
HTTP overhead, then logical disk fetches including browser cache hits.
Sampled peak memory sums Linux renderer RSS about once per second through
repeat compilation. Shared pages can be counted more than once. Browser
processes are independent. Neither physical memory nor the exact peak is
implied. Compare matched rounds before drawing conclusions about small
changes. The command retains failures in the JSON lines and refuses to
summarise incomplete samples.
