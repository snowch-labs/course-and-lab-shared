# Protected Browser Linux rc.3 publication

**Both stages are held.** This [manual workflow](../../.github/workflows/rc3-publish.yml)
prepares GitHub Releases for the base and C development profiles. It has
no Pages job. The [historical correction](../source-release/README.md)
has its own decision, tag and two-file boundary.

## Proposed delivery

The project requires anonymous source verification before offering a
binary. Two fixed prereleases allow that test without changing a previously
published release. Neither becomes Latest. No tags or releases are
created during PR checks. The owner must approve the delivery arrangement.

| Stage | Tag | Allowed assets |
|---|---|---|
| sources | v0.1.0-rc.3-sources | base-corresponding-source.tar, c-dev-corresponding-source.tar, complete-corresponding-source.tar, SHA256SUMS, output.sha256 |
| binary | v0.1.0-rc.3 | SHA256SUMS, output.sha256, complete-offline-release.tar |

The [release wording](NOTICE.md) is combined with direct versioned links,
sizes and digests for each asset. The binary page links all three source
downloads. The C supplement requires base. Complete source covers both
profiles and is included byte for byte inside the offline tar. The outer
inventory lists the four tars. Both stages carry its detached digest. Preserve both verification
files with the offline copy. Never substitute GitHub's generated snapshots.

## Private verification

The required PR workflow rebuilds and compares both assemblies and
verifies the existing historical correction. The [release packager](package_rc3.py) accepts only the verified result2
inventory and builds the six files twice in temporary runner storage. It excludes
the withdrawn intermediate, site directory and all other review outputs.
The [candidate verifier](candidate.py) checks the exact file set, types,
sizes and SHA-256 values against separate delivery pins. The private
[production results](../distribution/rc3/RESULTS.md) remain unchanged.
It reads back the embedded complete source, notices, build instructions
and obligations. The source-only publisher continues to use its own
directory. No tar, recovery kit or binary is uploaded as a CI artifact.

From a clean Linux checkout with Git, Docker, Python 3.11+, Bash and the
[production prerequisites](../distribution/RELEASE.md), run privately
with enough free space for the full build plus roughly 3 GB of staging.

```bash
set -euo pipefail
umask 077
export GITHUB_WORKSPACE="$PWD" GITHUB_SHA="$(git rev-parse HEAD)"
export RUNNER_TEMP="$(mktemp -d)"
export GITHUB_STEP_SUMMARY="$RUNNER_TEMP/summary"
python3 -B -m unittest discover -s platform/binary-release -v
bash platform/source-release/build.sh --stage-rc3
python3 -B platform/binary-release/candidate.py "$RUNNER_TEMP/release-out/rc3"
```

## Assembly and release identities

The frozen private build still rejects approval of that intermediate.
Its security refresh inventory starts with `6c8255b2`. Packaging retains the
original source recipe byte for byte, including its unapproved obligations
record. It updates the introductory delivery text and build instructions,
adds the packaging script to the standalone source sets and rebuilds the
offline source link, checksums and tar files. The runnable files do not
change. Only the separate inventory starting with `d92b04f0` can enter the
release procedure. The archived assessment is evidence of the issues to
resolve. It cannot grant distribution authority. See [decision.json](decision.json)
for the full digests and separate per-issue decisions.

## Activation requires a separately reviewed candidate

1. Resolve the [distribution decisions](../../docs/licensing/decisions.md)
   with the owner. Obtain qualified advice for uncertain rights including
   historical remediation, linkage, exceptions and the proposed delivery
   route. Review pinned packages for security. Assign the retention
   maintainer and document a restore of this version from independent
   storage. The earlier correction ZIP covers different materials.
2. Keep the [private assembly gate](../distribution/rc3/gate.py) intact.
   A change to either inventory requires inspecting the changed files and
   rerunning full production CI and independent review. Review the new
   release wording and all four questions in the pinned assembly register.
   Resolve each with dated evidence before recording its disposition as
   `resolved`. A missing, added or pending item blocks both stages.
3. For each stage require a fresh independent review and full CI on
   the exact candidate. Keep the dated assessment, decisions and recovery
   records private. Bind each to the revision, version, profiles, tag,
   assets, notice, inventory and relevant CI evidence. Record distinct
   SHA-256 references in [decision.json](decision.json). The maintainer
   must inspect the originals. Digests alone cannot establish approval.
   Compute the reviewed controls digest with
   `python3 -B platform/binary-release/release.py fingerprint`. It includes
   the publisher, workflows, licensing documents and recipe, excluding
   the decision itself. Require separate owner approval and a reviewed PR
   for each authorisation. Repeat CI and review after any changes.
4. First approve only sources. After the approved merge and successful
   main CI, the owner may dispatch the sources stage on protected main
   with the exact main SHA, reviewed inventory digest and explicit publish
   selection. The read-only production job must succeed. Inspect the run
   and evidence before approving the protected release environment.
   Its job rebuilds from scratch. Only the final step receives GH_TOKEN.
5. Verify all anonymous source downloads and test extraction, package
   coverage, licences and keyboard navigation. Record the source tag's
   target commit and the access review digest for the binary decision.
   Require a new, separate binary approval and dispatch. The binary stage
   rechecks the source release identity, metadata and downloads before
   opening its draft and again before making the binary public. Neither
   stage authorises publishing a website.
6. Recheck the resulting tag and anonymous downloads. From a clean client
   run `python3 -B platform/binary-release/release.py monitor-sources` for
   sources alone, or `monitor` for both after binary publication. Repeat
   weekly while served and after migrations. Keep the original URLs and
   separately controlled recovery copies under the retention policy.

## Failure handling

Keep other writers away from the release and tags during a run. GitHub
cannot atomically check main, approvals, tags and every asset. The job
rechecks them before writes and verifies public results. An error can
leave a draft or a public prerelease. Stop and inspect actual state.
Preserve evidence privately and follow the [incident policy](../../docs/licence-compliance-and-remediation.md).
Never overwrite, delete, retag or retry automatically. A post-publication
failure requires prompt owner action. Do not enable downstream traffic.
PR simulations establish rejection behaviour only. Live permissions and
anonymous access require an authorised run.

## Combined recovery drill

Keep the historical correction and rc.3 backups in separate versioned
objects. Never attach them to a PR. The [rehearsal](rehearse.py) runs
offline without signing in, changing decisions or opening a release.
The production verification job checks the staged rc.3 archives and
proposed links. The following additional drill requires both private
backups, including the separately retrieved copies for a retention check.

Use a trusted clean checkout, Python 3.11+, Linux, GNU tar and Zstandard
with long-window support. Allocate 4 GB free in a private temporary
directory and allow for the decoder's 2 GiB window. Set TMPDIR to that
directory. Set OLD and KIT to absolute paths for the historical ZIP
and rc.3 tar.zst. Verify their identities against separately retained
digests. Run from the repository root.

```sh
umask 077
python3 -B platform/binary-release/rehearse.py restore "$OLD" "$KIT"
```

The command restores and verifies the two historical files, removes its
temporary extraction, then verifies the six rc.3 files, four internal
inventories, licence markers, embedded source and proposed download links.
After success keep the log, commit, store version IDs, verification date,
custodian and independent retrieval evidence privately. Never include keys,
signed URLs or credentials. On failure retain the original objects, stop
distribution and follow the remediation policy.

To recreate the rc.3 backup from a verified six-file stage, set STAGE to
its absolute directory and KIT to an unused absolute output path. The
reviewed backup used GNU tar and Zstandard 1.5.7. A different compressor
can produce different bytes. Investigate any mismatch without changing
the trusted pin. The historical ZIP uses its own recovery.py procedure.

```bash
set -euo pipefail
umask 077
python3 -B platform/binary-release/rehearse.py stage "$STAGE"
(
  cd "$STAGE"
  tar --format=gnu --owner=0 --group=0 --numeric-owner --mode=600 --mtime=@0 -cf - \
    SHA256SUMS output.sha256 base-corresponding-source.tar c-dev-corresponding-source.tar \
    complete-corresponding-source.tar complete-offline-release.tar |
    zstd -q --check -T1 -3 --long=31 -o "$KIT"
)
python3 -B platform/binary-release/rehearse.py restore "$OLD" "$KIT"
```

A local pass does not demonstrate separate custody, anonymous downloads
or permission to distribute. See the [decision sequence](../../docs/licensing/release-readiness.md).
