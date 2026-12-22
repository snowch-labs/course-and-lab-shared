# Lab changes

Use SHARED_REVISION from onboarding to locate the applicable
[shared standards](https://github.com/snowch-labs/course-and-lab-shared/tree/main/docs).
Read course-design-guide.md, learning-review.md, lab-acceptance.md and licensing-checklist.md.
Teach one observable skill with real results. Use v64 for any emulated OS, unless the course design guide's exception for another processor applies.
Preserve edits and test keyboard access, stale feedback and recovery.

Follow the shared guide’s humanisation review before publication. Run
the `humanizer` skill on prose that AI wrote or substantially rewrote.
If the skill is unavailable, follow the manual checks in the guide. Record the
method, scope, result and any reason for using the fallback in REVIEW.md.

Inspect paths before reading inputs. Exclude proprietary CUDA headers and unverified
interfaces, private data, binaries and secrets. Record provenance before adding files.
Maintain REVIEW.md and SITE.sha256 after rights review. Keep the original MIT notice.
Stage intended changes and run the README checks. Report missing evidence honestly.
Obtain owner approval before merging, publishing or deploying.
