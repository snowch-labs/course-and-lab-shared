# Verify the production profiles

**Publication is on hold.** [Verify v64 production profiles](../../.github/workflows/v64-release.yml)
builds [0.1.0-rc.3](rc3/README.md) with base and C development from
a verified, private rc.2 intermediate. Published release identities stay
immutable. Never ship the intermediate, which still contains BusyBox.

## Verify without publishing

Run the read-only workflow on the review branch. Same-repository pull
requests changing the guest, correspondence, profiles, distribution,
C development, licence or workflow also trigger it. The container gets
a read-only checkout and returns only the reviewed SHA-256 of the full
[output inventory](rc3/output.sha256). There is no binary upload or tag.

- Verify signed archived Debian indices and match binary packages and source
  parts to the locks. Reconstruct copyright notices, licence texts and
  corresponding sources, and reject any difference from reviewed hashes.
- Rebuild twice in separate directories using the same verified inputs.
  Compare each tar to the reviewed digest and both tars byte for byte.
  Verify the extracted inventory and run the Chromium C guest smoke test.
- Export the three historical sites in temporary storage. Check the files and source
  links over loopback HTTP, test rejection of damaged data and boot the
  static guest in Chromium. Exercise pkg-config, compilation, linking and
  execution without any course checkout. Course fixtures remain local.
- The container, LLVM, squashfs-tools, Node, Rust version and npm lock are
  pinned. Host utilities installed from Debian and browser dependencies
  can change. Any change to distributed bytes fails verification. Matching
  hashes establish identity with reviewed inputs, not legal clearance for
  a new component.

- Run the real historical archive and site tests. Build and inspect both
  successor disks, including the new init, tools and corresponding source.
  Compare complete outputs from two clean assemblies. Verify the final
  manifests, byte inventories and local source links. Boot both final
  profiles in Chromium and test the agent, shell, isolation and C tooling.

## Publication requires a separate decision

This verification workflow has no upload, approval or publication path.
Historical publisher scripts and their denial checks remain for reference.
The protected environment must stay in place. A future publisher needs
independent review, owner authorisation, protected branch and environment
checks, the exact approved inventory and a tested retention and recovery
policy. Neither a successful run nor a branch commit grants permission.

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
