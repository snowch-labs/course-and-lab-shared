# Choose the smallest environment that teaches the skill

| Lesson | Starting point | Evidence needed |
| --- | --- | --- |
| Browser API | [Native example](../templates/minimal-lab/) | Real API result, error feedback and accessible controls |
| Managed worker | [Shared shell](../platform/shell/README.md) | Start, cancel, failure, retry and idle recovery across lessons |
| Linux C | [v64 C rc.2 prerelease](../platform/distribution/rc2/README.md) | Cold boot, mount course files, build, diagnose, restore and reset |
| Networked systems or Slurm | Experimental | Two independent guests, isolated link, successful exchange, disconnection and reset |
| Linux firewall or eBPF | Requires guest validation | Kernel configuration, permitted operations, observable effects and cleanup inside an isolated lab |
| Systems performance | Requires measurement validation | Confirm counters exist and explain guest timing limits before drawing conclusions about hardware |
| CUDA | Separate simulator review | Verify provenance, supported operations and a known computation. Disclose simulation limits |

Every [emulated browser OS](course-design-guide.md#use-v64-for-browser-guests)
must use v64. Validate each OS and guest combination independently. The C
prerelease establishes no support for other kernels, GPU devices or networking.

For C, verify the [archive digest](../platform/distribution/rc2/SHA256SUMS) independently,
then follow the linked exporter instructions including loader and manifest pins.
Serve verified on-demand chunks and both matching source trees. A browser fetching
the release tar directly cannot rely on CORS or range support. Test real static HTTP
without interception, including corrupted chunks and missing sources.
Record launch, readiness and first useful result separately.

Use [shared lifecycle](shared-environment-design.md), [header controls](header-and-controls.md)
and [offline design](offline-update-design.md) where applicable. A native operation
with no persistent process needs no runner panel. Offer offline controls only
when the complete experience can be verified and repaired.
