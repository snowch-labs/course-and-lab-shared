# OpenBSD release and Pages decision

**Hold both channels.** Private engineering evidence, 16 December 2026.
The target is a verified static shell using the direct OpenBSD 8.0 amd64
CD and the pinned v64 runtime. The existing release workflows cover
different products. Do not feed this guest to the Linux publisher,
copy the private site to Pages, or offer the private Linux kit as its
corresponding source.

## Independent review

A separate read-only licensing reviewer with no implementation role
returned **HOLD** on baseline 6d0146f8b9ee4a635fa77d19bab669681b5ed692.
The reviewed 884-file site inventory is
`98dce3fba8ee4e94c1233520b48189de207310ef5978ede0381f4ad0c25c19a9`.
To reproduce, run inside the unmodified direct site from
[private reproduction](README.md#private-reproduction).

```sh
export LC_ALL=C
find . -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum
```

The reviewer checked both signed manifests, required inputs, 116
evidence records, 876 CD chunks, 47 file contents and the machine
symlink, separate kernel, six runtime files and matching nested and
standalone rc.3 source archive. There is no candidate CI run. The
review predates the console and the additional evidence below. This
technical assessment grants no distribution rights.

## Evidence and work before reconsideration

| Scope | Confirmed | Remaining action |
|---|---|---|
| [Guest and compiler](userland/README.md) | Signed file correspondence, static utilities, startup objects, LLVM and library evidence | Trace incorporated objects, include required notices, exceptions and build materials. The LLVM compilation exception does not cover distributing the compiler itself. |
| [Kernel](kernel/README.md) | 24 embedded arrays matched, including firmware, sequencers and fonts | Resolve the Adaptec generation revision discrepancy and downstream disclaimer terms. Review MCU data rights, linked drivers and conditional advertising clauses. |
| [Emulator and ROMs](firmware/README.md) | Both ROMs rebuilt byte identically. The runtime and selected evidence matched the private kit. | Resolve the DSDT licence version and IBM SHA notices. Check generated inputs, relinking and replacement. Revisit any other product using the same ROMs. |
| [Direct adapter](REVIEW.md#direct-boot-scope) | Omits the CD bootloader | Finish attribution and rights review. Preserve the original boot and verification materials. |
| Delivery | No public OpenBSD release, terms bundle or source offer was tested | Build a versioned notice and corresponding-source offer for this exact runtime. Verify anonymous access, recovery and downstream instructions. Keep it accessible before launching any guest. |

The independent reviewer matched a 192-byte xxHash table in cc at byte
37,832,528 and ld at byte 5,009,920. The signed LLVM Support xxhash.cpp
has SHA-256 `b47e89a65e40f34c7e336a58f1902c958b7bd90b3370bd497c8cb788eb40c2d4`.
Preserve Yann Collet's full BSD-2 notice. Under sys/arch/amd64/amd64,
conf.c, cpu.c and i8259.c have corresponding symbols dev_rawpart,
cpu_activate and i8259_default_setup. Review advertising mentioning
features or use for Charles Hannum, NetBSD Foundation and Wasabi Systems
acknowledgements. Assess the actual materials and applicable files
before deciding which clauses apply. A keyword hit alone is insufficient.

The maintainer must also replace the single-user root test setup with
an unprivileged workspace for learners, address entropy and clock
warnings and check patch status and isolation. The owner should resolve
uncertain rights with qualified advice. Reproduce a final candidate,
run full protected CI, obtain a fresh independent review of that exact
inventory, proposed communications and source delivery, and record
separate approvals for release and deployment. Historical Linux recipient
remediation remains distinct.

## Reproduce the private shell

The [private setup](README.md#private-reproduction) supplies OPENBSD_INPUTS,
OFFLINE, DIRECT_SITE, CHROMIUM, NODE_PATH and SCRATCH. Use a new directory
outside the checkout with at least 300 MiB free. No release authorisation
or hosting configuration is implemented here.

```sh
p=platform/experiments/openbsd
python3 -B "$p/private_shell.py" "$OPENBSD_INPUTS" "$OFFLINE" "$DIRECT_SITE" "$SCRATCH"
# Use the printed private output directory as OUT.
(cd "$OUT/openbsd" && sha256sum -c ../SHA256SUMS)
node "$p/shell/check.cjs" "$OUT"
```

The console uses a static subdirectory and the same guest setup,
verified kernel and on-demand CD reader as the tests. It starts only
on explicit request. No guest network, secret storage or upload is
provided. The site is intentionally limited to loopback. A hostname
check in JavaScript cannot protect files uploaded to a public server.
Never upload this directory, its images or the draft notices.

To try the same scratch fixture on a private machine, run
`python3 -m http.server 8080 --bind 127.0.0.1 --directory "$OUT"`
and open `http://127.0.0.1:8080/openbsd/`. Stop the server after testing.
A refresh discards the guest. The line console is intended for simple
ASCII commands. Interactive full-screen tools are outside its scope.

## Private smoke result

The final static fixture contained 887 files totalling 248,576,367
bytes. SHA-256 of its sorted relative-path SHA256SUMS was
`a449ee2cf21691df642ee4c6be6c0c4ce933ffca14e172452ca8c0a3a0dd76d5`.
This is the private inventory digest, not a release archive or an
independent approval. All files passed readback. Chromium used a real
loopback HTTP server under /openbsd/ without request interception.
No CD requests preceded Start. The guest returned OpenBSD 8.0 after
19 CD requests. Compiling and running hello.c produced Hello, C!
at 552 requests. After reset the compiled executable was absent in
the fresh guest at 562 cumulative requests. The earlier build before
adding the entry-point timing marker passed the same test.
