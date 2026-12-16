# Licensing review history

## 2026-12-16 — Browser Linux technical review

**Scope.** Technical evidence for the rc.2 correction, private rc.3
candidate and proposed hosting. Independent legal review and owner
distribution approval remain pending. These entries record the evidence
reviewed on this date, including earlier work.

| Evidence | Finding and action |
|---|---|
| [rc.2 assessment](../../platform/correspondence/ASSESSMENT.md) and [review lock](../../platform/correspondence/review-lock.json) | The withdrawn archive remains immutable. Historical glibc and runc material was assembled privately. Rebuilt all five locked archives and ran all 25 correspondence tests with ASSETS and PREVIEW on this review date. No correction was sent. |
| [Initial production run](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/49775578472) at 6c6e940 | Hosted base disk differed. Reproduced the mismatch with five inherited set-ID flags. Normalised those modes and added rejection tests while retaining the original disk pin. |
| [Production verification](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/49779544317) at edbe4ea | Passed after correction. Two clean assemblies matched the local inventory. Chromium verified both profiles and local source links. See [archive sizes, hashes and test limits](../../platform/distribution/rc3/RESULTS.md). No binary artifacts were uploaded. |
| [Policy preflight](https://github.com/snowch-labs/course-and-lab-shared/actions/runs/49785890152) at ef103d9 | Passed on the [remediation policy](../licence-compliance-and-remediation.md) branch. No distribution approval followed. |
| [Public package comparison](source-distribution.md) and [enforcement review](enforcement.md) | Checked Arch and Ubuntu package versions and archive hashes. Reviewed published licence texts and enforcement positions. Keep cross-host delivery pending a specific assessment. |

The reviewed rc.3 [output inventory](../../platform/distribution/rc3/output.sha256)
has SHA-256 `07fe35d5fcd7a76054adbb98bd9c5705603ef9619ba1946731987066c3c3d377`.
It identifies the full inventory. Individual archive digests differ.
See [outstanding decisions](decisions.md) before changing the hold.

## Recording the next review

Append a dated entry with reviewer and role, scope, revision, profile,
evidence links and digests, verification method, results and skips.
Separate observations from interpretations. Identify the corrective action,
remaining risk, responsible party and next review trigger. For approvals,
record the authorised scope, decision maker, date and decision reference,
or mark the decision pending. Keep private incident details outside Git.
