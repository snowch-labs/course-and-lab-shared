# Choose the smallest environment that teaches the skill

To count bytes, [try UTF-8](https://snowch-labs.github.io/course-and-lab-shared/lab/)
with JavaScript and the browser’s TextEncoder. To compile C with GCC,
[start Linux](https://snowch-labs.github.io/course-and-lab-shared/linux/)
on the v64 WebAssembly emulator. Allow 40 to 60 MB for the first start.

| Lesson | Starting point | Evidence needed |
| --- | --- | --- |
| Browser API | [UTF-8 example source](../templates/minimal-lab/) | Real API result, error feedback and accessible controls |
| Managed worker | [Shared shell](../platform/shell/README.md) | Start, cancel, failure, retry and idle recovery across lessons |
| Linux C | A pinned runtime-linux release with GCC | Cold boot, mount course files, build, diagnose, restore and reset |
| RISC-V assembly | A pinned runtime-riscv release: TinyEMU, under the [exception](course-design-guide.md#exception-a-course-that-teaches-another-processor). No version is released yet | Start, build, an assembler error, run, step, stop and restart |
| Networked systems or Slurm | Experimental | Two independent guests, isolated link, successful exchange, disconnection and reset |
| Linux firewall or eBPF | Requires guest validation | Kernel configuration, permitted operations, observable effects and cleanup inside an isolated lab |
| Systems performance | Requires measurement validation | Confirm counters exist and explain guest timing limits before drawing conclusions about hardware |
| CUDA | Separate simulator review | Verify provenance, supported operations and a known computation. Disclose simulation limits |

Every [emulated browser OS](course-design-guide.md#use-v64-for-browser-guests)
must use v64. Validate each OS and guest combination independently. The one
exception is a [course that teaches another processor](course-design-guide.md#exception-a-course-that-teaches-another-processor).

The demo pins runtime-linux v0.2.0-rc.2. It runs the C development guest with 256 MiB of memory.
Validate individual course workloads separately. The earlier rc.1 and rc.2
binaries remain withdrawn. [Request earlier source](licence-compliance-and-remediation.md#report-a-concern).

For future runtime reviews, verify the loader, manifests, on-demand disk
chunks and matching sources. Test real static HTTP without interception,
including corrupted chunks and missing sources.
Record launch, readiness and first useful result separately.

Use [shared lifecycle](shared-environment-design.md), [header controls](header-and-controls.md)
and [offline design](offline-update-design.md) where applicable. A native operation
with no persistent process needs no runner panel. Offer the full offline
control only when the complete experience can be verified and repaired. Until
then offer the lessons-only copy with honest text, as the
[offline design](offline-update-design.md) says.
