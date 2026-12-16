# A smaller native OpenBSD 8.0 LLVM build

**Private experiment. Keep distribution on hold.** For the portable C
guest, test an X86-only LLVM code-generation backend first. Preserve the
Clang driver, native assembler, optimiser, existing diagnostics, LTO and
LLD's ELF driver. Keep GPU and cross-target courses on separate profiles.
The probe proves a reduction in target registration references. It does
not establish a reduction in delivered bytes, startup time or licence
obligations. No modified guest executable has been linked or run.

## What the signed tree actually selects

OpenBSD's gnu/usr.bin/clang/Makefile.arch lists eight possible backends.
On amd64 the ordinary selection is X86 plus AMDGPU. Makefile.inc links
tools to static archives. Both clang/Makefile and lld/Makefile list
LLVM. The signed cc and ld have no libLLVM DT_NEEDED dependency in the
[guest inventory](../userland/inventory.txt). We also found both X86
and both AMDGPU target description strings from the signed target-info
sources in **each** pinned executable.

| Existing executable | x86 description offset | x86-64 | r600 | amdgcn |
|---|---:|---:|---:|---:|
| cc | 7,796,898 | 7,499,756 | 3,718,812 | 737,497 |
| ld | 3,992,119 | 3,833,492 | 1,978,798 | 449,965 |

Offsets are zero-based file bytes. A string match cannot identify all
linked objects or establish that a backend executes in a normal C build.
The separate LLD driver already selects lldELF and lldCommon. Changing
a generic upstream build option for COFF, Mach-O or Wasm would miss that
fact. LLD's ELF architecture files and Clang's frontend still contain
target-specific support beyond these native LLVM backends.

## A bounded change and measured references

[probe.py](probe.py) writes two modified native Makefiles to a **private**
overlay. Both retain their original contents outside the study edits.
In include/llvm/Config/Makefile it emits only native registrations in
the target, parser, printer and disassembler lists, and X86 in the
separate target MCA list. The latter previously included RISCV as well
as AMDGPU. In libLLVM/Makefile it omits six AMDGPU backend fragments,
listing 144 CodeGen translation units, 13 Desc, 5 Utils and one each
for AsmParser, Disassembler and Info. These 165 source inputs are
potential build reductions. Archives can already leave objects unused.

The probe runs the portable definition-generation recipes from each
configuration, extracts explicit InitializeAll calls from the signed
drivers and compiles small C++ translation units against the actual
LLVM TargetSelect.h. GNU nm counts undefined registration references
in **host probe objects**. No mock implementations are linked.

| Driver source | Original | X86-only |
|---|---:|---:|
| Clang driver | 4 | 2 |
| Clang cc1 | 10 | 5 |
| Clang cc1as | 6 | 3 |
| Clang reproducer | 0 | 0 |
| LLD ELF driver | 10 | 5 |

All retained names exactly match the corresponding X86 subset. These
counts overlap across sites. They measure direct call dependencies,
not executed constructors. Registration calls in main follow the
[measured initialisation window](../CPU.md). A shorter window would
require fewer linked initialisers or less work per initialiser. Confirm
that with link maps, ELF entry counts, actual tool launches and builds.

## Reproduction

Use the [private inputs](../README.md#private-reproduction) with the
verified direct site, Python 3, cryptography, GNU tar, GNU Make 4.4.1,
g++ 14.2.0-19 and GNU nm 2.44 on x86-64 Debian. Set OPENBSD_INPUTS,
DIRECT_SITE and SCRATCH to absolute paths outside the checkout. Keep
all extracted sources, overlays, objects and reports there.

```sh
p=platform/experiments/openbsd/lean-llvm
umask 077
export TMPDIR="$SCRATCH"
python3 -B -m unittest discover -s "$p" -v
python3 -B "$p/probe.py" "$OPENBSD_INPUTS" "$DIRECT_SITE" "$SCRATCH/llvm-a"
python3 -B "$p/probe.py" "$OPENBSD_INPUTS" "$DIRECT_SITE" "$SCRATCH/llvm-b"
cmp "$SCRATCH/llvm-a/study.json" "$SCRATCH/llvm-b/study.json"
```

Both private runs produced the same report, including hashes of the
modified Makefiles, definitions, generated configuration and probe objects.
SHA-256 was `0a712e04f6379c9e97d5a3d6ea381bbe5dec2e7ea49e7916c563198306969b11`.
All three standalone tests passed. [The 35 source pins](pins.sha256)
refer to signed OpenBSD src.tar.gz with SHA-256
`9984c74ff875b5ff041e4676a7f3e4e1ead2cc47a284d705eb9f37cbec4fe795`.
No native BSD make or full OpenBSD build environment was used.

## Next steps and scope

1. Use an isolated amd64 OpenBSD builder and the exact verified source
   tree. Build a clean baseline and then a separate clean object tree
   for the overlay. Regenerate TableGen outputs and headers before
   recompiling. The overlay leaves the general build graph and metadata
   alone. It can still generate AMDGPU tables. Do not install llvm-config
   or general SDK outputs from this experiment. Their metadata still
   describes the upstream target selection. Do not install over a host
   system. Fail the trial on missing dependencies or unexpected symbols.
2. Capture final link maps and check native targets with cc --print-targets.
   Compare archive inputs, both executable sizes, relocation counts,
   initialisation arrays, CD working sets and fault counts. Test ordinary
   CC-driven builds, invalid programs, assembly, optimisation, debug
   info, LTO, multi-file edits and binary hardening against the baseline.
3. As a separate trial consider deterministic section garbage collection
   after checking current link flags. The native builder already uses
   function and data sections. Initialisation arrays can keep code live.
   A shared libLLVM could reduce duplicate storage but may increase
   relocation costs and pull in more objects. A combined executable would
   still initialise on each exec and needs careful dispatch and isolation
   tests. Neither change is in this overlay.
4. Keep the [existing licence review](../userland/README.md), notices
   including the confirmed xxHash obligation, LLVM exceptions, historical
   component terms, build inputs and all source-access requirements.
   Audit retained frontend paths, generated tables and dependencies against
   the final link maps. Native Makefile rights and included material also
   need review before any external transfer. No licence reduction can be
   claimed until the shipped object inventory proves it. Require a fresh
   independent review and owner decision on the exact candidate.
