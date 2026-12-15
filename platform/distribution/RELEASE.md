# Verify a v64 release candidate

**Publication is on hold.** The [workflow](../../.github/workflows/release-checks.yml)
has read-only repository access. It creates no release, tag, cache upload,
Actions artifact or deployment. A green check never authorises publication.
Only the intact offline archive in [NOTICE.md](NOTICE.md) is reviewed.
Splitting it into assets or serving a lab online requires another review.

## What runs

| Check | Trigger | Evidence |
| --- | --- | --- |
| preflight | Pull requests, pushes to main and manual runs | Tests, tracked source screening, pinned inventory and build materials |
| reproduce | Manual run on private main or opted-in main pushes | Two complete temporary builds match the reviewed archive SHA-256 |

A skipped reproduction job provides no evidence of a full build. Record the
commit, both job outcomes and the archive digest when reviewing a candidate.
This snapshot includes the reviewed guest and emulator build inputs under
`build/platform/`. The verifier checks every build file before running it.
Development changes to other platform files require separate review before
inclusion in this candidate.

## Run privately

Use a clean trusted checkout on x86-64 Linux. Follow the
[tool versions](NOTICE.md#reproduction-and-review) and prepare the private
[review directory](README.md#assemble-the-reviewed-inputs). Store the guest's Debian
archives by SHA-256 in a separate cache. The emulator build needs network
access to the pinned upstream sources, compiler downloads and Cargo inputs.

```sh
cd platform/distribution
python3 -m unittest discover
python3 source_check.py
python3 release.py --preflight
python3 release.py --review /mnt/v64/review --guest-cache /mnt/v64/cache
```

Omit `--guest-cache` locally to fetch the locked Debian packages. Both runs
use new build directories on the same host, with a shared toolchain and
potentially shared download caches. Each assembles the guest from verified
Debian packages, builds the emulator and both ROMs, and verifies the entire
archive. The temporary outputs are discarded. This tests repeatability on
the configured host. It does not rebuild Debian itself.

For GitHub Actions, use a dedicated disposable runner labelled
`self-hosted`, `linux`, `x64`, `v64-review` with the paths above mounted
read-only and private temporary storage. Restrict the runner group to this
trusted workflow on main and restrict the `private-reproduction` environment
to main before connecting it. If those controls are unavailable, use the
local command. Never run pull request code on this runner. Destroy the
runner after each run, including cancellation. After merging, use **Run
workflow** on main. Set the repository variable `V64_AUTO_REBUILD=true`
only when the runner is ready for automatic checks on each main push.

## Resolve failures

- If a package changes, reconcile each disk, version, binary hash, source
  descriptor, source part and copyright notice. Inspect upstream terms,
  source availability and exceptions, including the [Slurm assessment](slurm-review.md).
- If hashes differ, investigate the inputs, tools and outputs. Never update
  pins solely to get a passing build. Review any new inventory and archive
  digest independently. Protect changes to the workflow, verifier and pins
  through required review. The pins live in the same repository as the code.
- If the source screen fails, investigate the path without printing secret
  values. It checks selected filenames, NUL bytes and common credential
  patterns in the current tracked tree. It cannot establish copyright
  provenance or detect every secret.

## Before changing visibility

1. Review all refs and history, including removed files, third-party patches,
   notices, issues, pull requests, Actions logs and retained artifacts.
2. Disconnect private runners and remove private configuration before making
   the repository public. The private job is skipped on public repositories.
   Continue reproduction in an isolated trusted checkout.
3. Obtain separate owner decisions for repository visibility and binary
   distribution. Before distribution, review the actual delivery route,
   notices and access to corresponding sources, run the guest and offline
   delivery checks, and verify the exact bytes to be published.
