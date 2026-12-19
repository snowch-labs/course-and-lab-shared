# Release pipeline

Merging a reviewed pull request to `main` is the only human step in a
release. After the merge, [the release workflow](../../.github/workflows/release.yml)
builds the pair, checks it, publishes it and checks the public downloads.
There are no environment approvals, workflow inputs or hand-copied values.

The owner chose this on 2026-12-19. Nobody sees the exact bytes of the
files before they become public.

## Cut a release

1. Add release notes under `notes/`. Start from [notes/example.md](notes/example.md).
2. Fill in [manifest.json](manifest.json). See
   [manifest.example.json](manifest.example.json) for the shape. The
   example is illustrative only. Its revision is a placeholder, so it
   cannot run as it is.
3. Open a pull request with both files. Finish review, including the
   independent licensing review that [AGENTS.md](../../AGENTS.md) requires,
   before you merge. The merge publishes.

`manifest.json` fields:

| Field | Meaning |
|---|---|
| `tag` | New tag, such as `v0.1.0-rc.7`. It must not exist yet. |
| `title` | Release title. |
| `notes` | Notes template, `notes/<name>.md`. |
| `course.repository` | Course repository, `snowch-labs/<name>`. |
| `course.revision` | Full course commit to build. It must be on the course's `main`. |
| `assets.source`, `assets.offline` | Names of the two release files. |
| `expect` | Optional. `source_sha256`, `fixed_inventory_sha256` and `profile_sha256` pins. The build job and the publish job both check them. A pair that differs fails. |

`null` means there is nothing to release. After a release, set it back to
`null` in a later pull request. Until then every push to `main` downloads and
checks the published release again. A failed re-check fails the run and
changes nothing. Only a definite failure in the run that publishes withdraws
the bundle. See "Re-runs and recovery".

The notes may use these placeholders: `{{tag}}`, `{{title}}`, `{{revision}}`
(the shared commit), `{{course}}`, `{{course_repository}}`,
`{{inventory_sha256}}`, and `{{source_name}}`, `{{source_url}}`,
`{{source_size}}`, `{{source_sha256}}` with the same four for `offline`.
Any other `{{...}}` fails. The rendered notes must contain
"Use trusted code only", "Keep secrets and sensitive work out of it.",
both file digests and the inventory digest.

## What happens after the merge

The push to `main` runs "Verify v64 release inputs". When that run passes,
it starts "Release from manifest" for the same commit. You can also start
it by hand from `main`. It takes no inputs.

1. **plan** (`contents: read`, `actions: read`) checks the gates below and
   decides what to do. A `null` manifest ends the run here and it passes.
2. **build** (`contents: read`) checks out this commit as the shared
   runtime, the course at `course.revision`, and the shared revision that
   the course pins as `REV` in its `build.py`. It runs [build.sh](build.sh),
   which is the reviewed RC.6 `capture.sh` with values from the manifest.
   It does not check the course's `pages.sha256`, which only approves
   manual deployments there. The course build reads the tag and
   `assets.source` from this commit's `manifest.json` to name the release
   on its pages.
   No token reaches the build steps. It records the sizes and digests and
   uploads the pair as a workflow artifact kept for one day.
3. **publish** (`contents: write`) runs only [pipeline.py](pipeline.py). It
   never runs anything from the build. It checks the gates again, checks the
   pair matches what the build recorded and that `source.tar` and
   `SHA256SUMS` inside the bundle match the standalone files. It checks the
   bundle has `OFFLINE.md`, `BUILD-LICENSE.txt` and
   `web/<course>/review/GPL-2.txt`, `LGPL-2.txt` and `LGPL-2.1.txt` as
   regular files. It recomputes the fixed inventory and profile digests
   from the bundle, as [build.sh](build.sh) does, and checks any pins. It
   reads `course.sha256` at the course revision and checks the inventory
   against it with the course's own rule (see the contract below). It
   renders the notes, creates a draft, uploads both files and checks
   GitHub's sizes and digests. Then it publishes both files in one change
   as a prerelease that is not marked latest. Last, it downloads both files
   without credentials and compares every byte.

The artifact is acceptable because publication follows within minutes and
the bundle carries its complete source. While it exists, anyone signed in
to GitHub can download it from the run page.

Gates checked in code before anything changes:

- repository ID `1497718558`, ref `refs/heads/main`, and the ref is protected;
- the workflow is `.github/workflows/release.yml` on `refs/heads/main`;
- the event is `workflow_run` or `workflow_dispatch`;
- the commit is the checkout and the current head of `main`;
- the latest `release-checks` push run for that commit passed;
- the course revision is on the course's `main`. The GitHub compare API
  for `<revision>...main` must say `ahead` or `identical`;
- the tag does not exist yet, unless it already has a published release.

The tag and the shared runtime are the commit that carries the manifest.

## Re-runs and recovery

A run never touches another release, and never moves or reuses a published tag.

- If `main` moves before the publish job starts, the run fails without
  changing anything. The run for the new head of `main` does the release.
- A draft for the tag whose notes start with
  "Do not publish. Release pipeline draft" is left from a failed attempt.
  The next run deletes it and builds again. Any other draft for the tag
  stops the run. Remove it by hand.
- If the tag already has a published release with both files, the run only
  checks the release again and downloads both files. A release not created
  by `github-actions[bot]`, such as one published by hand, fails the check.
- A tag without a published release stops the run. Check where it came from.
- Downloads are retried for about seven minutes. A complete file with the
  wrong digest fails at once.
- After publication, reads of the release and the tag are retried about
  once every ten seconds for a minute. Read errors and a release that
  still reads as a draft are retried.
- If a definite check fails after publication, the run deletes the bundle,
  keeps the source and fails. Definite means wrong metadata, wrong tag,
  wrong digests, wrong public bytes, or downloads that fail for seven
  minutes. Later runs then fail with "published but incomplete". A
  published tag is never reused, so the fix is a new tag in a new pull
  request.
- If GitHub gives no answer within that minute, the run fails and deletes
  nothing. Deleting needs the same API that did not answer. Both files
  were published in one change, so a public bundle has its source beside
  it. Re-run the workflow. The re-run checks the release again. If that
  check fails, withdraw the bundle by hand.
- If the publish job is killed between publishing and the last check,
  for example by a runner loss or the job timeout, the bundle stays public
  and unverified, with its source. Re-run the workflow. The re-run checks
  the release again and changes nothing. If that check fails, withdraw the
  bundle by hand.

To re-run, use "Re-run jobs" on the failed run or start the workflow by
hand on `main`.

## What no person checks any more

- the exact bytes, sizes and digests of both files;
- the inventory, the guest snapshot and the rendered notes;
- the fixed inventory and the profile, unless the manifest pins them;
- the public downloads.

Review of the manifest, the notes template, the course revision and the
code is the whole human check. It happens before the merge.

## How `main` is protected

Merging is now the approval, so this matters. Ruleset 29595369
"Protect main", read on 2026-12-19, is active on the default branch only.

- It requires a pull request, with zero approving reviews. Review threads
  must be resolved.
- It requires the `preflight` check from GitHub Actions, on an up-to-date
  branch.
- It blocks force pushes, deletion and creation of the branch, and
  requires linear history.
- It has no bypass actors. There is no classic branch protection.

Weak points:

- With zero approvals, anyone with write access can merge their own pull
  request and so publish a release.
- Only `preflight` is required. The release tests in `rc6-local-tests` do
  not block a merge, but a failure blocks the release.
- No ruleset covers tags. Anyone with write access can create, move or
  delete a tag, including a release tag. The pipeline checks the tag
  only when it runs.
- Repository admins can change or turn off the ruleset.
- Anyone with write access can start the workflow by hand. It can only
  release what `main` already says.

## Contract for course repositories

A course repository can find a release by polling, without a token:

- a published prerelease, not a draft, created by the workflow token
  (`author.login` is `github-actions[bot]`), with tag `T` and exactly two files,
  named as in `manifest.json` `assets.source` and `assets.offline`
  (`c-foundry-source.tar` and `c-foundry-offline.tar` for C Foundry). The
  `digest` field of each asset in the GitHub API is its pin;
- tag `T` points at the shared commit whose `platform/release/manifest.json`
  has `tag` equal to `T`. Its `course.repository` and `course.revision`
  name the course commit the bundle was built from. Read it at
  `https://raw.githubusercontent.com/snowch-labs/course-and-lab-shared/<T>/platform/release/manifest.json`;
- the offline bundle has the RC.6 layout: `SHA256SUMS`, `source.tar` and
  `web/<course>/...`. The standalone source equals `source.tar` in the bundle.

C Foundry's `release.py` also requires the following. The publish job
checks the first three before it creates the draft.

- The course revision is on the course's `main`.
- Every file in `course.sha256` at that revision appears in `SHA256SUMS`
  as `<course>/<path>` with the same digest. Other `<course>/` rows are
  allowed only under `linux/` or `review/`. No row is `<course>/release.json`.
- `SHA256SUMS` has exactly one row outside `<course>/`, under
  `course-and-lab-shared/`.
- Shared Pages keeps serving that source copy byte for byte at the same
  path, with no redirect. Do not move or change it while a release that
  lists it is live.

A consumer may require proof that this pipeline made a release:

1. the release `author.login` is `github-actions[bot]`;
2. the commit that tag `T` points at is on shared `main`;
3. a `release.yml` run for that commit concluded `success`, with its
   `publish` job successful.

Any workflow in this repository with `contents: write` can also create a
release as `github-actions[bot]`. Use all three, not the first alone.

Each publishing run writes the tag, inventory, both sizes and digests,
the shared commit, the course revision and these proof rules to its run
summary.

## Limits

The pipeline is tested with mocks only. No real release has run through
it yet. RC.6 continues on its own workflows and files.

The fixed inventory and profile digests computed in Python match the RC.6
pins in `platform/rc6-build/capture.sh` for the published RC.6 bundle.

The RC.6 course build rewrites `index.html` and
`chapters/first-program/lesson.mjs`. The published RC.6 bundle does not
match `course.sha256` at C Foundry `886723c`, so the publish job would
refuse it. A course revision passes only if its `course.sha256` lists the
files as the build ships them.
