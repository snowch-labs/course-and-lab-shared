# OpenBSD cold startup in v64

Private investigation, 16 December 2026, starting at `61138fe` on
`perf/openbsd-v64-feasibility`. Distribution remains on hold.

**Keep direct boot for the next private portable C prototype.** The largest
gain came before the kernel printed its banner. Even with its full symbols
and the original CD, the verified kernel entered OpenBSD in 2.24 seconds
instead of 206.01. A writable shell took 13.44 seconds instead of 217.35.
There was no need to remove drivers from GENERIC or restore saved state.
The remaining wait is mostly first use of the compiler and linker.

## Cold trials

Seconds from the first browser-side setup step through each milestone.
First includes source creation, compilation, linking, execution and return
to the shell. Repeat is the duration of a second build under a new name.
MiB are cumulative encoded HTTP body bytes. CD reads count fetched chunks.
Trials 8–10 retain gzip and use the simulated delay.
Each successful run printed `Hello, C!` twice with zero exit status.

| Trial | Setting | Banner | Select sh | Writable | First | Repeat | MiB to shell / first | CD reads to shell / first |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline | CD boot | 206.01 | 215.18 | 217.35 | 268.28 | 7.31 | 38.71 / 173.71 | 136 / 676 |
| 1 | Prototype without symbols | 2.38 | 11.06 | 13.06 | 54.40 | 7.39 | 38.71 / 173.71 | 136 / 676 |
| 2 | Prototype with symbols | 2.24 | 11.37 | 13.44 | 61.46 | 10.65 | 38.71 / 173.71 | 136 / 676 |
| 3 | Separate kernel, 256 KiB | 2.60 | 14.21 | 17.14 | 65.37 | 8.27 | 20.66 / 156.16 | 10 / 552 |
| 4 | Same CD, 64 KiB | 2.38 | 13.58 | 16.11 | 67.01 | 7.26 | 20.02 / 130.71 | 27 / 1798 |
| 5 | 64 KiB, fdc0 disabled | 2.58 | 13.07 | 15.40 | 63.61 | 7.44 | 20.02 / 130.71 | 27 / 1798 |
| 6 | 256 KiB, HTTP gzip, retry | 2.05 | 11.04 | 12.83 | 60.96 | 9.71 | 19.32 / 77.52 | 10 / 552 |
| 7 | Gzip, early read-ahead | 2.00 | 12.43 | 14.35 | 58.96 | 8.74 | 77.52 / 77.52 | 552 / 552 |
| 8 | 40 ms, demand | 2.06 | 12.16 | 14.83 | 87.38 | 7.51 | 19.32 / 77.52 | 10 / 552 |
| 9 | 40 ms, early read-ahead | 2.45 | 14.41 | 16.34 | 58.30 | 8.21 | 77.52 / 77.52 | 552 / 552 |
| 10 | 40 ms, read at compile | 2.13 | 11.84 | 14.24 | 60.46 | 8.83 | 19.32 / 77.52 | 10 / 552 |

Each row represents one successful fresh Chromium 160.0.8195.19 process
on a shared four-CPU host with memory-resident files, no-store loopback
HTTP, a single emulated x86-64 core and 768 MiB guest RAM. The clock
includes network reads, verification, decompression, guest creation,
mounting writable /tmp and shell round trips. Browser launch and navigation
to the blank test page are separate. The harness and adapter are local test
code. Some runs overlapped image preparation or another waiting guest.
Small timing differences do not establish a ranking. These tests give
neither warm-cache distributions nor peak renderer memory. All results
apply to this [minimal exercise](README.md#what-the-learner-could-do).

## What changed

1. Replaced the emulated CD loader with a browser-built Multiboot v1
   image for the exact pinned ELF. The first attempt lacked symbol metadata.
   Discard it, including its faster first program timing.
2. Preserved 4,917,936 bytes of ELF metadata and checked the guest banner.
   The same CD chunks and kernel were used as the uncompressed baseline.
   This isolates the pre-kernel path as the main cause. It does not
   apportion that cost between BIOS I/O and emulated loader instructions.
3. Moved the kernel outside the CD. The browser verifies the packed file
   and the decompressed 33,274,491 bytes before constructing the handoff.
   CD boot programs and boot.conf are absent. Ten chunks get to the shell,
   then 542 more are fetched through the first result.
4. Quartering the chunk size saved 25.45 MiB through Hello but more than
   tripled the request count. Retain 256 KiB for latency testing.
5. Disabling fdc0 in the kernel configurator saved 0.71 s in one pair.
   The extra interactive boot step has no clear speed benefit.
6. HTTP gzip on 256 KiB chunks halved bytes to the first result. The retry
   used exactly the same 552 chunk indices as trial 3.
7. Reading ahead from VM creation shaved 2.00 s off that first result
   on loopback, within plausible host variation. It brought forward
   58.19 MiB of traffic for someone who might only need a shell.
8. Adding 40 ms to each CD response raised demand time to the first result
   by 26.42 s. The compiler phase alone took 72.44 s.
9. At that delay early read-ahead saved 29.08 s through the first result,
   with all 552 parts already fetched by the prompt.
10. Starting the same read-ahead at the compile command saved 26.92 s
    (31%) over delayed demand. It was 2.16 s behind early read-ahead
    while preserving the 19.32 MiB shell cost. This is the best trade-off
    to validate in a lab with an explicit Run action.

## One failed measurement

The first attempt at trial 6 timed out at the 600 s harness limit.
The terminal showed a shell prompt immediately followed by an asynchronous
fd0 device report. The old harness required the prompt to be the last
bytes of output. This was a missed prompt, so neither a precise writable
shell time nor a successful compilation can be inferred for that attempt.
The table includes the successful retry. The corrected harness recognises
a prompt at the beginning of a line in this controlled transcript. A test
replays the observed sequence and checks for false matches. For arbitrary
learner output use an explicit guest protocol.

A separate confirmation of trial 6 after the prompt fix passed in Chromium.
The banner appeared at 2.486 s, the writable shell at 13.536 s and the
first result at 61.011 s. Repeat took 8.421 s. The same 552 chunks and
81,281,243 encoded bytes were fetched through the first program.

## Next decisions

Keep the pinned GENERIC kernel, a data-only CD and demand reads for shell
users. For an explicit first C build, test compile-triggered read-ahead
against a broader set of lessons and devices. A normal terminal has no
such trigger without integration. Do not infer intent by logging commands.
Use ordinary static files where HTTP compression is unavailable. Compare
the 156.16 MiB demand path there before making any bandwidth claim.

The [earlier Debian and FreeBSD comparison](README.md#original-cd-boot-measurements)
saw a 42–47 s Debian shell and a 53–61 s first program. The OpenBSD
prototype now warrants a matched comparison. Debian already provides a
much broader environment. A 48-path fixture cannot establish parity with
a full course. Profile the remaining Clang and linker CPU and disk work,
measure memory and repeat cold and warm trials before any OS decision.

The adapter uses a fixed physical layout for this kernel, q35 and 768 MiB,
reserving the top MiB. It creates a fresh random region on each boot. The
test compares two images byte for byte outside that region and checks
the entry, zero fill and metadata. This does not establish guest entropy
quality or isolation. The missing seed, clock warning, root shell, updates,
required tools and [licensing gaps](REVIEW.md#direct-boot-scope) remain
open. Re-derive and test the layout for any new kernel or machine.

## Reproducing the direct configurations

Use the [private setup](README.md#private-reproduction) including CHROMIUM,
NODE_PATH, p and d. Keep both the source evidence and the rc.3 kit. The first
two prototypes used the original CD, reading the verified kernel region
through the CD cache before handing it to v64. The retained adapter starts
at round 3 with full metadata and the same kernel in a separate file.
The first prototypes loaded the kernel after the runtime. The final harness
starts both loads together. Use one browser per invocation.

```sh
node "$p/boot.cjs" "$d/direct/site" direct
node "$p/boot.cjs" "$d/small/site" small
NO_FLOPPY=1 node "$p/boot.cjs" "$d/small/site" small
(
  export HTTP_GZIP=1
  TRACE="$d/order.json" node "$p/boot.cjs" "$d/direct/site" direct
  PREFETCH="$d/order.json" node "$p/boot.cjs" "$d/direct/site" direct
  export CD_DELAY_MS=40
  node "$p/boot.cjs" "$d/direct/site" direct
  export PREFETCH="$d/order.json"
  node "$p/boot.cjs" "$d/direct/site" direct
  ON_COMPILE=1 node "$p/boot.cjs" "$d/direct/site" direct
)
```

HTTP_GZIP simulates a host serving precompressed CD parts. The local
server compresses each requested part at level 3 inside the timed run.
The browser decodes it before the existing size and hash checks.
No specific static host has been verified to offer this content coding.
The separate kernel needs no such host feature. CD_DELAY_MS delays each
CD response only, after compression. This isolates added disk latency
without simulating a bandwidth cap, TLS, loss or the rest of the network.

TRACE records completed CD requests from a successful cold demand run.
Order may vary. The trusted local file includes the exact manifest digest.
Each guest has its own cache. Four concurrent readers call the same
verified disk API as demand reads. Nothing in the trace supplies data or
overrides a digest. An invalid trace or failed prefetch stops this test.
Keep demand mode as the default. A production read-ahead path should
recover from transient transport failures and still reject corrupt data.
DEBUG_GUEST=1 samples the serial output locally for troubleshooting.
