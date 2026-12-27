# Working in course-and-lab-shared

Read the [quality guide](docs/course-design-guide.md) and [acceptance criteria](docs/lab-acceptance.md).
[Automate the owner's steps](docs/course-design-guide.md#automate-the-owners-steps): a check, a generated page or an issue
instead of a manual step the owner must remember; ask decisions as questions and do the steps.
For any review of a course or migration, follow the [conformance review brief](docs/conformance-review-brief.md).
When a change adds, rewords or removes guidance that a course must follow, update
[conformance/rules.json](conformance/README.md) in the same change.
Keep shared changes here. A migration needs its own scope and review in the consuming lab.
Use [runtime profiles](docs/runtime-profiles.md). Every emulated browser guest requires v64,
except under the [exception for another processor](docs/course-design-guide.md#exception-a-course-that-teaches-another-processor).
Keep the starter independent of parent paths and include its hidden workflow in exports.

Before publishing AI-generated or substantially AI-rewritten prose, follow
the [humanisation review](docs/course-design-guide.md#humanisation-review).
Run the [Humanizer skill](https://github.com/blader/humanizer) on the
changed prose. If the skill is unavailable,
perform the same editorial checks manually. Record the method, scope and
outcome in the PR. Explain any fallback.

Before staging, inspect paths first. Exclude CUDA interface replacements, proprietary headers,
libcuda, generated binaries, credentials and private session records. Never read excluded
CUDA implementation files. Follow [licence review](docs/licensing-checklist.md) before importing
anything. Preserve upstream notices and check all changed files including test inputs.
Never refresh a hash just to make CI green.

Before changing dependencies, build inputs, linking, distribution, hosting or
source access, read the [licensing due diligence](docs/licensing/due-diligence.md).
Update affected evidence and decisions in the same change and append a dated
[review entry](docs/licensing/review-history.md). Record checks, skips, risks,
responsible parties and pending approvals. Revisit these records on a material
licence finding or correction. Keep confidential case details outside Git.

For reports, failed licence checks or missing source, follow the
[compliance and remediation policy](docs/licence-compliance-and-remediation.md).
Preserve evidence privately and escalate affected distribution to the owner.
Do not contact others or resume distribution without explicit authority.

For each release candidate or corrective distribution, commission a fresh, read-only
licensing subagent in a separate context with no implementation role. Follow the
[independent review procedure](docs/licence-compliance-and-remediation.md#independent-licensing-review).
Record the exact commit, inventory SHA-256, profiles, CI run, file evidence, gaps and
verdict in the PR. Re-run both full CI and review after changes. A builder cannot
approve its own work. Hold distribution for missing evidence or unresolved findings.
Escalate uncertain rights to the owner for qualified advice. Never represent automated
review as a legal opinion or as authority to distribute.

Required preflight checks tracked inventories and review evidence. For changes to
distribution materials, run the [full private checks](platform/correspondence/README.md)
with ASSETS and PREVIEW and report any skips. Passing preflight does not clear
[open licensing decisions](platform/correspondence/REVIEW.md) or authorise publication.

After staging intended files, run from this root on Linux with Node 22+, Python 3 and Chrome
(set CHROMIUM to the Chromium executable if needed).

```sh
set -eu
git diff --cached --check
python3 platform/distribution/source_check.py
(cd platform/distribution && python3 -m unittest discover && python3 -m unittest discover -s ci && python3 release.py --preflight)
(cd platform/c-dev && python3 -m unittest discover && node --test parts.test.cjs startup.test.mjs runtime.test.mjs)
(cd templates/minimal-lab && npm ci --prefix tests --ignore-scripts --no-audit --no-fund && python3 check.py)
```

For shell changes run the [shell checks](platform/shell/README.md). For release inputs follow
[protected verification](platform/distribution/RELEASE.md). Record actual evidence, gaps and
human decisions in the PR. Never change or replace the files of a published version. Withdraw a
binary only after a failed check or on retirement under the
[delivery policy](docs/licence-compliance-and-remediation.md#source-and-binary-delivery).
Never delete or replace a published release's source files. The only exception is the owner's
recorded decision in an incident under "Contain" in the
[incident procedure](docs/licence-compliance-and-remediation.md#respond-to-a-report-or-failed-check),
with a corrected, separately named source file published beside it. This repository and each
runtime repository stay public and are never made private, deleted or transferred.
Obtain explicit owner approval
for merging, publishing binaries, changing visibility or deploying a site separately.
For a release made by the [release pipeline](platform/release/README.md), the owner's approval
to merge the manifest change is also the approval to publish it. Under the
[runtime release contract](docs/design/runtime-release-contract.md), the owner's approval to merge
a reviewed change to the protected `main` of a runtime or course repository is also the approval
to deploy that commit to Pages, lesson-only edits included. The deploy runs from the merged commit
on `main` and only after its checks pass. A deploy of a runtime's Pages site that only removes hosted
versions never waits for approval. No deploy that removes source, or the RC.4 runtime or base source from
shared Pages, is approved by a merge or exempt. That is a retirement under the decisions. A suspended
version comes back only through the pull request that clears the suspension and records the incident
steps. This repository's Linux demo is a consumer under the contract, with its pin in `runtime.json`,
so the same rule covers its own Pages site: a merge to `main` deploys it. Its legacy workflows keep the
separate approval.
