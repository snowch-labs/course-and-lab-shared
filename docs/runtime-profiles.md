# Choose the smallest environment that teaches the skill

| Lesson | Starting point | Evidence needed |
| --- | --- | --- |
| Browser API | [Native example](../templates/minimal-lab/) | Real API result, error feedback and accessible controls |
| Managed worker | [Shared shell](../platform/shell/README.md) | Start, cancel, failure, retry and idle recovery across lessons |
| Linux C | [Private v64 C candidate](../platform/distribution/rc3/README.md) | Cold boot, mount course files, build, diagnose, restore and reset |
| Networked systems or Slurm | Experimental | Two independent guests, isolated link, successful exchange, disconnection and reset |
| Linux firewall or eBPF | Requires guest validation | Kernel configuration, permitted operations, observable effects and cleanup inside an isolated lab |
| Systems performance | Requires measurement validation | Confirm counters exist and explain guest timing limits before drawing conclusions about hardware |
| CUDA | Separate simulator review | Verify provenance, supported operations and a known computation. Disclose simulation limits |

Every [emulated browser OS](course-design-guide.md#use-v64-for-browser-guests)
must use v64. Validate each OS and guest combination independently. The C
prerelease establishes no support for other kernels, GPU devices or networking.

The rc.2 download was withdrawn. Keep the successor private. Check
its [output inventory](../platform/distribution/rc3/output.sha256) and run
the complete verification procedure before testing either profile. Keep
the sibling source directory available on loopback. The C supplement
requires base. The complete source download covers both profiles.
Use real HTTP without interception. Test corrupt chunks and missing sources.
Verify trusted loader and manifest pins before starting any guest.
Record launch, readiness and first useful result separately.

Use [shared lifecycle](shared-environment-design.md), [header controls](header-and-controls.md)
and [offline design](offline-update-design.md) where applicable. A native operation
with no persistent process needs no runner panel. Offer offline controls only
when the complete experience can be verified and repaired.
