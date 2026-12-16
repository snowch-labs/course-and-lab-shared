# OpenBSD 8.0 amd64 direct kernel evidence

**Hold distribution.** The signed GENERIC kernel contains embedded
firmware even without an optional firmware set. Disabling guest networking
does not remove driver code or data. This private review from 16 December
2026 supplements the [component assessment](../REVIEW.md). It covers only
the kernel. Review v64, the ROMs, the direct boot adapter and userland
separately.

## Exact evidence

The signed bsd SHA-256 is
`44c203162335dc90bc253cd4ee01b24c29e0d0a700c332f29fd5febb0729d431`.
The signed sys.tar.gz SHA-256 is
`964b1aed7839b86f4e010a0fdd03dcd409e6f569e69fe85f95e5fceb740c2aaf`.
The compressed direct kernel decompressed to the same bsd. The generator
matched all 24 selected ELF objects to little-endian initialisers in the
signed source tree. Each match records the source path, file digest,
symbol, file offset, length and exact byte digest. Two different local
symbols called seqprog were resolved by comparing their bytes. Only the
matched variants of conditionally defined arrays count.

| Signed source under sys/dev | Objects | Bytes | Review action |
|---|---:|---:|---|
| microcode/isp/asm_*.h for 1040, 1080, 12160, 2100, 2200, 2300, 2400 and 2500 | 8 | 740,962 | Preserve each QLogic copyright, conditions, disclaimer and non-endorsement term with binaries. |
| microcode/adw/adwmcode.c | 3 | 16,688 | Reproduce the NetBSD Foundation notice, conditions and disclaimer. Keep the Advanced System Products comment intact with source. |
| microcode/aic7xxx/aic79xx_seq.h and aic7xxx_seq.h | 2 | 6,824 | Resolve the generated-source history and downstream disclaimer requirement below. |
| pci/if_rgereg.h with pci/if_rge.c | 7 | 74,520 | Carry both Kevin Lo notices. Verify the separate provenance and rights for MCU register/value data. |
| wsfont/spleen*.h for 8x16, 12x24, 16x32 and 32x64 | 4 | 86,016 | Preserve Frederic Cambus copyright, conditions and disclaimer for binary distribution. |

The generated AIC headers cite older revisions than the signed source
tree. For aic79xx the header identifies .seq 1.6 and .reg 1.5 while
the tree has 1.9 and 1.9. For aic7xxx those pairs are 1.19 and 1.10
versus 1.22 and 1.11. This mismatch alone does not prove that generated
bytes or terms changed. Compare the cited revisions, including licence
history, and reproduce the arrays with the appropriate assembler.
The current .seq and .reg files offer alternative terms. The Justin T.
Gibbs and Adaptec permissive route requires a substantially similar
no-warranty disclaimer and a condition carrying that requirement into
further binary redistribution. Preserve the source conditions unchanged
and avoid endorsement. Review this route and downstream packaging before
electing it. Do not silently choose the GPLv2 alternative.

## Candidate notices and advertising

The wider scan flags C sources with at least four distinct function-like
names present as ELF functions, plus explicitly required files. It examines
amd64 and common code, excluding other architecture trees. This produces
1,066 candidate paths. The draft extracts matching comments for 1,063,
including SPDX markers and public-domain statements. Two generated AIC
headers and sys/ufs/ufs/ufs_quota_stub.c had no hits. No licence can be
inferred from an empty result. Names can collide, as with separate
crypto and standalone library paths. Inlining, assembly, generated files,
small objects, headers and unmatched data can all evade this screen.

123 candidate paths contain advertising wording. Review the linked
objects, individual terms and the communication that would trigger each
clause. Examples include sys/dev/ic/dc.c with 52 shared function names
and Bill Paul wording, sys/arch/amd64/amd64/cpu.c with 18 and NetBSD
Foundation wording, and sys/arch/amd64/amd64/conf.c with four and Charles
Hannum wording. The kernel ISO reader sys/isofs/cd9660/cd9660_vfsops.c
contains Regents terms. Its cd9660_mount and cd9660_mountroot functions
appear in this kernel. Keep its binary notice and non-endorsement terms.
The separate CD bootloader findings do not establish kernel obligations.

Obtain a complete link map or equivalent evidence, account for embedded
data beyond this sample, reconcile every applicable licence text and
acknowledgement against actual distributed files, and review source
availability, packaging and promotional wording. The draft includes
false positives and potentially incomplete comments. Never serve it
as a notice bundle. No rights or advertising decisions are approved here.

## Private reproduction

Use the [verified private inputs](../README.md#private-reproduction),
Python 3.12 with cryptography, and a new output directory within a
private scratch area outside the checkout. From this directory run

```sh
umask 077
export PRIVATE_KERNEL_REVIEW="$SCRATCH/kernel-review"
python3 -B evidence.py --private-review "$OPENBSD_INPUTS" "$DIRECT_SITE" "$PRIVATE_KERNEL_REVIEW"
python3 -B -m unittest -v
```

Two scans produced byte-identical review.json with SHA-256
`747c2a60a56e3e010d5d006418a321a7e3089b81077db8d5bb55fde96f829762`
and candidate-comments.txt with SHA-256
`8c68fd8fde19924f55265677e93c181a95ad0dba4a74bcea0665a138aaca9eea`.
Both remain private. The four tests cover ambiguity, malformed data,
checkout refusal, review readback and altered output. The CLI refuses
operation without the private flag. Success verifies the pinned draft
and still reports HOLD. It cannot approve a release.
