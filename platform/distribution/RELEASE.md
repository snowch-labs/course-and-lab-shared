# Verify a v64 release candidate

**Publication is on hold.** [Build and release v64 C](../../.github/workflows/v64-release.yml)
targets the [intact rc.2 bundle](rc2/NOTICE.md) and [static export](rc2/README.md).
The workflow builds the checked-out revision with pinned C and base build
trees. A changed product requires separate review of its sources, licences
and digest. The published rc.1 release and tag are independent.

## Verify without publishing

Run the workflow on main with **publish** unchecked. Same-repository pull
requests changing C development, distribution, the licence or release
workflow also run verification. The hosted runner mounts the checked-out
source read-only in a
disposable container. There is no binary upload, cache export or tag.
The summary records the [expected SHA-256](rc2/SHA256SUMS) after success.

- Verify signed archived Debian indices and match binary packages and source
  parts to the locks. Reconstruct copyright notices, licence texts and
  corresponding sources, and reject any difference from reviewed hashes.
- Rebuild twice in separate directories using the same verified inputs.
  Compare each tar to the reviewed digest and both tars byte for byte.
  Verify the extracted inventory and run the Chromium C guest smoke test.
- Export the three sites in temporary storage. Check the files and source
  links over loopback HTTP, test rejection of damaged data and boot the
  static guest in Chromium. Exercise pkg-config, compilation, linking and
  execution without any course checkout. Course fixtures remain local.
- The container, LLVM, squashfs-tools, Node, Rust version and npm lock are
  pinned. Host utilities installed from Debian and browser dependencies
  can change. Any change to distributed bytes fails verification. Matching
  hashes establish identity with reviewed inputs, not legal clearance for
  a new component.

## Publication requires a separate decision

**Publication is blocked.** The [licence guard](../correspondence/guard.py)
runs after owner verification. Open decisions, an unapproved review or
a mismatch with the pinned offline archive prevent transfer. Keep rc.2
immutable. A successor needs reviewed assets and a publisher targeting
that exact new version and digest.

Only after clearance and owner authorisation, dispatch from main with **publish** selected.
Review the verification summary, workflow revision, [notes](ci/release-notes.md)
and [archive digest](rc2/SHA256SUMS) before approving **release** in Actions. Approval permits public
artifact transfer as well as publication. Reject or cancel to stop.

The workflow checks the main SHA, environment ID, main-only branch rule,
disabled admin bypass and the approval from snowch for this run. It repeats
verification on a fresh runner before transferring the two files via an
Actions artifact with one-day retention. A separate job with write access
uses the built-in GitHub token. It refuses any existing rc.2 tag, release
or draft. It creates an empty prerelease draft at the verified main SHA,
checks the notes, uploads by draft ID and verifies both asset digests
before publishing. The workflow never deploys websites.
It then checks the public downloads. A failure after publication requires
manual investigation. Inspect partial uploads before starting a new run.
Reruns cannot publish. Protect main and require review for workflow changes.

## Base runtime checks

The [base workflow](../../.github/workflows/release-checks.yml) is read-only.
The following instructions cover the original [base archive](NOTICE.md).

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
