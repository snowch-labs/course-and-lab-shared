# Recovering and delivering the historical source correction

**Hold.** No public correction exists. This procedure covers the single
[rc.1 and rc.2 correction](../corrections/README.md). It grants no
permission to distribute a runtime, the old review archives or rc.3.
The [notice](NOTICE.md) is a draft for a future release.

## Verify and recover privately

On a clean Linux checkout with Git, Docker, Bash, Python 3.11+ and access
to the pinned upstream inputs, run from the repository root in private
storage with ample space for the production build. The build also verifies
the successor profiles. Its container receives no repository token.

```bash
set -euo pipefail
umask 077
export GITHUB_WORKSPACE="$PWD" GITHUB_SHA="$(git rev-parse HEAD)"
export RUNNER_TEMP="$(mktemp -d)"
export GITHUB_STEP_SUMMARY="$RUNNER_TEMP/summary"
bash platform/source-release/build.sh
cd platform/source-release
python3 -B recovery.py backup "$RUNNER_TEMP/release-out/source" "$RUNNER_TEMP/v64-source-recovery.zip"
python3 -B recovery.py restore "$RUNNER_TEMP/v64-source-recovery.zip" "$RUNNER_TEMP/restored"
diff -qr "$RUNNER_TEMP/release-out/source" "$RUNNER_TEMP/restored"
```

The ZIP is unencrypted. Keep it private on independently controlled storage
with restricted access and recoverable encryption keys. Retain a trusted
copy of the reviewed commit and these pins separately. Never put the kit,
approval documents, credentials or recovery records in Git or Actions
artifacts. The ZIP contains exactly two files.

| File | Bytes | SHA-256 |
|---|---:|---|
| v64-source-recovery.zip | 863826265 | cad72fb6002d05c47090f343c3fc2185552977a6da94554adea117956f3d3a8b |
| v64-0.1.0-rc.2-sources.1.tar | 863825920 | 851ce564d208a5199b149a37252e5d094ec515d8866a22f198315e87173c541e |
| SHA256SUMS | 95 | 3700aed46a19f6985dd710c5993206e2f81f07b9a6869142a691360211e95336 |

The retention maintainer must retrieve the stored ZIP on a clean machine.
Run the following from the trusted checkout, replacing the input path
with the retrieved file. Use an empty private working area outside Git.

```bash
umask 077
dest="$(mktemp -d)"
python3 -B platform/source-release/recovery.py restore /private/v64-source-recovery.zip "$dest/source"
```

The verifier checks the ZIP, both files, the embedded inventory
(`e71056e1bc5cfdd68a0b119395356fc082fd3a3bef57b70163d508b0e291c192`)
and 1,177 entries without unpacking the tar. Record the custodian, date,
storage system and version, commit, digests and restore result privately.
Repeat after storage changes and at each retention review. Local and CI
round trips alone cannot demonstrate independent retention. A restore
never grants authority to upload or replace an asset.

## Before an approved source-only release

1. Resolve [open rights and remediation questions](../../docs/licensing/decisions.md).
   Obtain qualified advice where required, independent technical review,
   evidence of separate recovery, recipient and notice approval and explicit
   owner authority for these two source files and this channel. Keep the
   five dated records private. Each must identify its exact scope and
   candidate. Assign a named retention maintainer.
2. In a separate reviewed PR update [decision.json](decision.json) with
   the SHA-256 of each distinct record, maintainer, status `approved` and
   the output of `python3 -B platform/source-release/publish.py fingerprint`.
   The fingerprint covers the tracked controls, workflows, notice, pins
   and build inputs, excluding the decision itself. Hashes reference
   evidence. Reviewers must inspect the originals and verify authority.
   Repeat full CI and independent review at the final head. Obtain separate
   merge approval. Any changed controls require fresh evidence.
3. Only with current owner approval, after green main CI, the owner may
   dispatch [the manual workflow](../../.github/workflows/source-correction.yml)
   on protected main with the exact commit, tar digest and publish selected.
   A read-only production rebuild and restore precede the protected
   `release` job. Inspect the exact commit and run before approving that
   job. No retries, alternate refs, external artifacts or caller-supplied
   upload paths are accepted. The protected job rebuilds from scratch.
4. The publisher checks live main, successful main CI, environment,
   approval, release identity and assets. It creates a new draft for
   `v0.1.0-rc.2-sources.1`, uploads only the two pins and checks their
   GitHub digests before making the prerelease public. Never edit an old
   tag or release. Do not allow concurrent manual release or tag changes.
   GitHub provides no atomic check across these separate operations.
5. A failed run may leave a private draft or an **already public** release.
   Stop, preserve evidence and alert the owner privately. Inspect state
   before any separately authorised recovery. Never retry blindly or
   silently replace content. Follow the [remediation policy](../../docs/licence-compliance-and-remediation.md).
   Leave the recipient page and contact decisions separate.
6. After authorised publication, verify both unauthenticated downloads
   again weekly and after migration using
   `python3 -B platform/source-release/publish.py monitor`. It hashes
   the entire response after trusted HTTPS redirects and verifies the
   inventory. Test extraction and package coverage before updating
   recipient links or undertaking approved outreach. Follow the
   [retention policy](../../docs/licensing/decisions.md) while copies
   remain in use. Escalate failures immediately.

PR tests simulate release writes and redirect handling. Only an authorised
live release can establish actual token permissions, tag creation, public
visibility and anonymous access.
