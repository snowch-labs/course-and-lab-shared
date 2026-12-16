# Production integration evidence
## 2026-12-16 · rc.3 security refresh

The [reviewed security inputs](SECURITY.md) replace the previous private
runtime. Base and C development booted locally under Chrome for Testing
160.0.8195.19. The base made no requests to the development layer. Both
passed shell editing and service recovery. C passed 9p import, pkg-config,
shared and static linking and Hello, C! Two fresh WebAssembly builds matched
b43a4c824d0c6f08965de0f2eb679e7da0a2d52c39617f76f4f6ccc131203b35.
The local private assembly inventory is
`aa57d52019c38cd3cd599a8f59b7f9c8a34d17a85ec5cd59077a39e24fec399c`.
The separate six-file delivery inventory is
`5afb5426d1bd59dcf086efba0572d5a9e86df953cf81e4233a2f371e818e06b6`.
Use the new head's PR evidence for full production CI and independent
assessment. The earlier records below refer to superseded inputs.
All distribution decisions remain on hold.


Branch integration/v64-busybox-free starts at 1f0804b, the verified Bash
guest experiment. Only the private verification path may consume the
withdrawn intermediate. No public URL, release tag or approval exists for
this candidate.

The historical review rebuilt all five archive hashes from the untouched
rc.2 SHA-256 d4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a.
All 25 correspondence tests passed with ASSETS and PREVIEW populated,
including full tar readback and local source-link checks. The original
archive is insufficient on its own. Keep the correction for prior recipients
separate. See [historical decisions](../../correspondence/ASSESSMENT.md).

Two clean guest builds verified 40 signed-index inputs and compared
identical. Three early boot and five Debian rejection tests passed. The
original C disk is unchanged. Both intermediate guest profiles booted
in Chromium. Console editing, timeout, recovery, restart and C exercises
passed. Base issued zero C requests. The sample used independently written
fixtures. No consuming course was modified or tested in full.

## Production verification

Two fresh Linux builds on one host reproduced the complete 780-entry
intermediate and each compared byte for byte with the retained archive.
The local runs used cached, digest-checked Debian, Node and Closure inputs,
a local Git mirror of the pinned upstream commit, Rust 1.97.0, LLVM 18,
GCC 14 and the signed Debian indices. They ran the build stages directly,
outside GitHub's container. The historical checks also passed a second
time with freshly fetched source inputs and the shallow upstream checkout.

The legacy browser lesson, modular profiles, damaged disk and manifest
tests passed. Static export checked 1,675 HTTP objects and 767 index links.
The intermediate smoke test passed diagnostics, editing, save, restore
and incremental compilation. Those restore checks cover the historical
guest only. The production guest always starts fresh.

At 6c6e940 the first local assembly and two clean assemblies matched all
1,158 output inventory entries. The [inventory digest](output.sha256)
covers the staged site, three source downloads and the offline archive.
All eight production policy tests passed. The site occupied about 257 MB.
Chromium 156 over loopback verified the keyboard-accessible source links
and sizes without starting the VM. Both final profiles booted. Base made
47 base requests and zero C requests. C development made 50 base and
281 C requests, including the integrity probe. Tests exercised shell
editing, interruption, guest service restart, 9p, Python, pkg-config,
C compilation, diagnostics and static and shared library clients.

### Reproducing the hosted permission discrepancy

[The first hosted run](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/49775578472)
failed at base readback. Restoring setuid on mount, su, umount and
ssh-keysign and setgid on unix_chkpwd reproduced the hosted SHA-256
`f7bb673ecce4bfdd617fb743d81f09cad6826847ae4b72f216734c4509a6256e`.
Root extraction kept those flags. Ordinary user extraction cleared them.
Normalising the five reviewed regular files to 0755 reproduced the
original pinned base disk, unchanged boot archive, manifests and loader.
Unexpected modes or links fail closed. Six Debian tests now pass.
Only the source-bearing archives, source-link page and checksums changed.
These are the revised private outputs.

| Private file | Bytes | SHA-256 |
|---|---:|---|
| complete-offline-release.tar | 1,070,479,360 | `7f8a38a1700311e52a4413dae779479063a72fa87ea6845ce8bce0e44e3b06a2` |
| sources/base-corresponding-source.tar | 417,689,600 | `ff1e56157518af0564fb36d7acb58923c91712c3b2dac002f3a0b735e9933ac2` |
| sources/c-dev-corresponding-source.tar | 658,135,040 | `110c4771f573af64d74ea85965d35287a6a6278aa7a9bbddb9ed142e7df2a5f6` |
| sources/complete-corresponding-source.tar | 814,755,840 | `8d555004f24d13138e8b90b7396fec444160f27264a9a8e2f9531fd43449455f` |

GNU tar extraction and sha256sum readback passed on the offline bundle,
its site and the three source archives. The 83 base records and 89 C
records all resolve to notices and source descriptors. The C supplement
requires base. The offline copy includes complete source once. Only its
link page and corresponding inventory differ from the modular site.

## Remaining decisions

- The rc.2 static BusyBox and tini combinations and their historical GCC
  exception review concern previous recipients. Do not ship that archive
  again. No source correction has been delivered to recipients in this work.
- For rc.3 review the individual upstream grants, linked code, marketing
  acknowledgements and documentation against the intended distribution.
  Confirm security support for the pinned packages. The source assembly
  checks do not independently recompile every upstream Debian package.
- Keep the sibling source layout private. Decide hosting, anonymous
  availability monitoring, retention, recovery and downstream duties
  before any authorisation. The verification workflow exports only an
  inventory fingerprint. There is no publisher for this candidate.
- This scope excludes networking labs, GPU infrastructure and full
  consuming courses. The C guest still lacks perf.

## Source and library review revision, 2026-12-16

The following private inventory supersedes the source archives above.
The initial review rejected d692664 for an inaccurate LGPL summary.
These hashes include the correction and the detached digest instructions.
The outer inventory SHA-256 is `b28362ed0c79d34ebd2e3f355e41e517fa22b2c45afe1510fcce0c21c28168d4`.
The boot archive, disks, firmware, emulator, manifests and loader are unchanged.
The differences are confined to notices, instructions, the obligations
register, library use, links, archives and checksums.

| Private file | Bytes | SHA-256 |
|---|---:|---|
| complete-offline-release.tar | 1,071,984,640 | `84aded16269537b8801508805a4fbad75cf9a4ea237c9b270be224f5545f064e` |
| sources/base-corresponding-source.tar | 419,112,960 | `24cc8852a2a8b844778e43b4af36183d941e34b7f21ef1610f3d04191606b63c` |
| sources/c-dev-corresponding-source.tar | 658,155,520 | `af3d6a34d778690572666a49fd8d0bd057660e90dcaa4588425d54359e161f94` |
| sources/complete-corresponding-source.tar | 816,199,680 | `77675b46cef4797113c55cc6d72c2b982cb5cb066e60a41bcdc4edeb5559caef` |

The local gate read back the recipe against the build tree in both
standalone source archives. The final ELF scan found direct library
dependencies for 369 base and 174 C paths. Rebuilding and relinking
the kmod tools with a modified internal library emitted the expected
marker with unchanged version output. This probe uses the host toolchain.
It checks relinking only. See PR #14 for independent findings and CI.
The owner selected a hosting preference and retention policy. Actual
public access, recovery, historical correction and rights remain open.
