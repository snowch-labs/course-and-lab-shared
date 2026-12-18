# Private rc.4 verification

[Workflow](../../.github/workflows/rc4-verify.yml) ·
[Candidate recipe](../fast-release/README.md) ·
[Archived research](../../docs/performance-research.md)

The workflow verifies Browser Linux 0.1.0-rc.4 base and C development.
The reviewed inventory SHA-256 is
`176133b9d293b7cfca8d88ad785c5cb78a9995acbade276919942358f8ad2506`.
Neither route has an upload, publication or deployment step.

## Two ways to run

1. A same-repository pull request touching production inputs or workflow
   files runs the current production check and the additional Fast check
   on the PR merge commit. The existing required `preflight` job requires
   both results. The Fast job runs on a fresh GitHub-hosted runner without
   access to the release environment. Fork changes to these inputs require
   a maintainer-reviewed branch in the repository.
2. After separate merge approval, an owner can select **Actions → Verify
   private v64 rc.4 → Run workflow** on protected main. Enter the full
   current main commit and the reviewed inventory hash above. Inspect
   the SHA and inputs before approving the `release` environment. Only
   the first attempt is accepted. Start a new dispatch if main moves.
   The guard checks the live main commit before and after the build.
   This approval permits verification only. Environment approval can
   be given by the initiating owner under current repository settings.

## Build and evidence

The runner stages the original Git recipe and a second copy containing
only that recipe, the Fast input list, external pin and local tests and
recovery driver. Inputs are mounted read-only. The pinned Debian container
runs the original parent checks and packaging, installs host build tools
from verified Debian packages, checks nine additional tool hashes and
runs two fresh Fast builds against the verified parent. The builds compare
all six files. The final checks cover archive and source correspondence,
Chromium, corrupted disk rejection, modified libc, modified libkmod and
local backup restoration. Missing tools, a different hash, a changed
checkout or a failed test stop verification. Do not refresh pins on failure.

Use a disposable Linux amd64 runner with Docker and room for the parent
build plus at least 24 GiB of scratch. Large build trees are removed
between trials. Everything under /work is container-local. The digest and
check results in the Actions logs are public on a public repository.
Keep credentials, learner files and sensitive evidence out of the job.
For a local preflight from the repository root run

```sh
python3 -B -m unittest discover -s platform/fast-ci -v
python3 -B -m unittest discover -s platform/fast-release -v
for script in platform/fast-{ci,release}/*.sh; do bash -n "$script"; done
```

Record the run URL, exact commit, both profile results and inventory for
independent review. The temporary restore checks byte integrity. Follow
the [offline review](../../docs/licensing/rc4-offline.md) for delivery,
security and licence checks. Verification does not authorise publication.
