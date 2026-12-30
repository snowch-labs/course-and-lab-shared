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

## Course source releases

A course publishes the source of the binaries it serves as a GitHub
release of its own repository, with
[course-source-release.yml](../../.github/workflows/course-source-release.yml)
and [course.py](course.py). It is separate from the historical
correction above: it does not change how the correction runs, its
`decision.json` or its pins. One thing does change. `publish.py
fingerprint` hashes every tracked file under `.github/workflows` and this
folder, so its value now covers `course-source-release.yml` and
`course.py` too, and any later edit to them changes it. `decision.json`
holds `null` for it (status `hold`), so no recorded approval is affected.
A future sign-off of the correction would also cover these files. As in the
[release pipeline](../release/README.md), merging the reviewed pull request
to `main` is the only human step. There are no environment approvals or
workflow inputs to fill in by hand.

The course's inventory pins every file by name, size and SHA-256, so
review sees each digest before the merge. It has:

```json
{"release": {"repository": "snowch-labs/<course>", "tag": "source-YYYY-MM-DD",
             "title": "...", "target": "<full commit on the course's main>"},
 "assets": {"<file name>": {"size": 123, "sha256": "<64 hex>"}}}
```

Other fields are the course's own. An asset may give `name` when its
file name differs from its key.

### How a course adopts it

Add a job to the course workflow that runs on its pull requests and on
pushes to `main`, and make the deploy wait for it. Pin the workflow by
full commit:

```yaml
  source-release:
    permissions:
      contents: write   # only the publish job inside asks for these two, and it runs only on main
      statuses: write
    uses: snowch-labs/course-and-lab-shared/.github/workflows/course-source-release.yml@<full commit>
    with:
      inventory: sources.json
      notes: source-release-notes.md
      fetch: python3 -B source_release.py fetch "$SOURCE_DIR"
```

The `fetch` line is an example; each course writes its own. Network
Lab's, for instance, first takes Debian's keyring from a pinned image and
checks its SHA-256. `fetch` is Bash, run in the course checkout with its
full history, before shared's code is checked out. It must put every
pinned file in `$SOURCE_DIR`. Other files there are ignored.

Pin the workflow to a commit on shared's `main`, and have the course's CI
check that, as it checks its other shared pin.

### What each run does

On a pull request only plan runs. It passes with "It will be published
when this merges" when the tag has no release and no tag, and fails as
below otherwise. After the merge, each push to `main` runs:

1. **plan** (`contents: read`, `statuses: read`) reads the release for
   the tag.
   - Published, and its files (from the paginated assets endpoint) are
     exactly the inventory's names, sizes and digests, and the tag names
     `target`, and a run has downloaded every file without credentials
     (below): nothing to do. The run passes and changes nothing. This is
     the cheap check on each push: a few API reads, no download.
   - Published and matching, but not yet downloaded: verify. Only the
     publish job runs, and it downloads every file.
   - Published with other files, or a tag from another commit: the run
     fails. A published release is never changed. Publish under a new
     tag in a new pull request.
   - A tag with no published release: the run fails. Find out where it
     came from. Do not reuse the tag.
   - Otherwise it checks that `target` is the commit being run or an
     ancestor of it, and goes on.
2. **fetch** (`contents: read`) runs the course's command, then copies
   only the pinned files and requires each one's size and SHA-256 to be
   the inventory's. Any difference fails the run before anything is
   written. The files go to the next job as an artifact kept for one day.
3. **publish** (`contents: write`, `statuses: write`) runs no course
   code. Publish jobs of one course run one at a time, so a waiting run
   finds the release published and only checks it and, if no run has yet,
   downloads it. It checks the release again as plan
   does, checks the files again, and deletes any draft left with the tag.
   It never deletes a published release. It creates a draft, not marked
   latest, and uploads every file. It reads the draft's files back through
   the paginated assets endpoint and requires them to match exactly.
   It checks no one else published or tagged meanwhile. Then it publishes
   the draft, still not latest, in one change. Last, it checks the
   release, the tag and the files again, and downloads every file without
   credentials, comparing size and SHA-256.

**The full download happens once per release, and no run passes before
it.** When every file has downloaded without credentials with its size
and SHA-256, publish sets the commit status
`source-release/downloaded/<tag>` (state success, by
`github-actions[bot]`) on the release's `target` commit. plan treats a
published release as done only when the newest status of that name is
that one. Without it, every run on `main` downloads every file again in
its publish job, so a run that publishes and loses its downloads, or is
cancelled before them, is followed by runs that cannot pass until a full
download succeeds. That holds for "Re-run failed jobs", "Re-run all jobs"
and the next push alike. The status only records a download; it does not
change the release.

After publication nothing is deleted. A definite failure (wrong tag,
wrong files, wrong public bytes) fails the run with an error that says
what to do: keep the release, tell the course owner, and publish again
under a new tag if a file is wrong. No answer from GitHub, or downloads
that keep failing, fail the run and ask for a re-run. The re-run checks
the published release again and downloads every file; it changes only
the status. plan does not compare an existing release's title and notes;
it warns when they differ from the inventory and the notes file.

`test_course.py` covers each of these paths against a fake GitHub. Only
a real run can show the token's permissions and public access.
