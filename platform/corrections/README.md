# Historical source correction verification

**Private candidate only.** [Recipient instructions](../../docs/licensing/historical-source.md)
cover the affected versions. The older five review archives include
a binary offline archive and a partial supplement. None is an asset
of this proposal. The only proposed files are the one source tar and
its external SHA256SUMS, byte-identical to [expected.sha256](expected.sha256).

## Reproduction

From a clean checkout on Linux amd64 with Bash, Docker, Git and Python 3.11+
run the read-only [production job](../../.github/workflows/v64-release.yml)
or run the current wrapper locally with upstream access.

```bash
set -eu
export GITHUB_WORKSPACE="$PWD"
export GITHUB_SHA="$(git rev-parse HEAD)"
export RUNNER_TEMP="$(mktemp -d)"
export GITHUB_STEP_SUMMARY="$RUNNER_TEMP/summary"
bash platform/source-release/build.sh
```

The wrapper retains the production Docker image, curated recipient
tree, full ci/build.sh procedure and external rc.3 digest comparison.
It introduces two read-only mounts for the correction and four historical
project files. The frozen wrapper checks both source builds against the
reviewed pin and exports checksums only. The [current wrapper](../source-release/build.sh)
also stages the two source files in temporary runner storage for the
[recovery drill and protected source-only procedure](../source-release/README.md).
Publication remains on hold.
For private inspection after the regular build inside the container run

```bash
cd /source
python3 -B /correction/prepare.py /work/history /historical \
  /work/intermediate/v64-c-dev-0.1.0-rc.2.tar /work/inspection
```

The [rc.1 inventory](rc1.sha256) is the unmodified SHA256SUMS extracted
from the original digest-verified release. The test compares it with the
rc.2 inventory, authenticates the four project files from ad11c4a against
the rc.1 inventory and checks the reconstructed C records. Every original
file except the runtime and the generated HTML index must resolve at the
correct hash for its version. The historical complete source input and
Rust sources are pinned independently. Only permitted source paths are
imported. Original archives from upstream can include their own fixtures
and generated data. This is a source distribution, not a claim that every
upstream source package consists solely of plain text.

## Before any delivery

1. Record the independent review of the exact commit, SHA-256, full CI
   and proposed notice. Resolve open permissions under the
   [remediation policy](../../docs/licence-compliance-and-remediation.md).
   Obtain separate owner approval for the actual assets and channel.
2. Assign the owner of retention and monitoring. Maintain an independently
   controlled recovery copy and test restoration against the reviewed pin.
   A temporary build directory cannot meet this requirement.
3. Use a separate protected release operation with the exact two-file
   allowlist. Preserve both historical tags. Verify the versioned links
   anonymously from a clean client, allowing ordinary trusted HTTPS release
   redirects. Verify final hashes, extraction and package coverage. Do not
   substitute GitHub's generated project source archive.
4. Only after verification, update the recipient page with the working
   links, date and checksums. Review the original distribution locations.
   With explicit authority notify identifiable recipients and mirrors.
   Keep the delivery record and confidential details outside Git. Verify
   weekly and after migrations. Follow the remediation policy on failure.

A successful build does not determine whether rights continue, establish
delivery to earlier recipients or authorise a successor release.

For security rebuilds after e8376b4, use the current wrapper above.
It mounts the frozen recipe for assembling the historical tar separately
from the current production build. The original verify.sh is retained
for recipients reproducing that frozen tree only.
