# Start a lab repository

Choose one observable learner outcome and a [runtime](runtime-profiles.md).
The [starter](../templates/minimal-lab/) teaches UTF-8 using a browser API.
It needs no guest, package registry at runtime or external web assets.

## Run a clean copy

From a reviewed shared checkout that contains the template, use Bash, Git,
Python 3.10+, Node 22+, npm and Chrome on Linux. Set CHROMIUM to an absolute
executable path if Chrome is outside /usr/bin/google-chrome.

```bash
set -euo pipefail
dest=../my-lab
mkdir "$dest"
git archive HEAD:templates/minimal-lab | tar -x -C "$dest"
git rev-parse HEAD > "$dest/SHARED_REVISION"
cd "$dest"
git init -b main
git add .
npm ci --prefix tests --ignore-scripts --no-audit --no-fund
python3 check.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory site
```

Look for `Browser exercise passed` before the server starts.
Open [the local lab](http://127.0.0.1:8000/). Predict 1 for A, replace A with é,
then try 2. Reload and check that the edit survived. Stop the server with Ctrl+C.
The archive includes the hidden workflow and lab-specific agent instructions.
SHARED_REVISION records which shared rules and starter were used.

## Make it yours

1. Replace the example and its browser assertions together. Give one prediction,
   one real operation, feedback for a plausible mistake and a fresh transfer task.
   Choose a unique storage key and test recovery. Add only controls that apply.
2. Complete the [licence checklist](licensing-checklist.md) and update the site
   inventory after review. Record evidence in REVIEW.md. Review `sha256sum site/*` against
   SITE.sha256 for the flat starter. Check staged paths with
   `git diff --cached --name-only`. From the existing lab directory repeat
   `python3 check.py` after each edit. Run the server again to preview. Never publish the checkout or test dependencies.
3. With approval, create an empty private repository in snowch-labs. Push a
   reviewed initial baseline including the workflow. Then give the repository
   the standard settings with the [repository setup script](../platform/tools/repo-setup/README.md).
   Follow "Set up the repository" below. Require independent review of
   licence records, hashes and changes to CI. Use a branch for subsequent work.
4. Before delivery complete [acceptance](lab-acceptance.md) on the actual site
   path. Obtain separate deployment approval. A template copy does not inherit
   future fixes. Compare SHARED_REVISION with the next reviewed shared commit
   and port changes with tests in a PR.

## Who approves a pull request

The owner decided this on 2026-12-23, for the repositories of snowch-labs.

**The owner's yes comes first** for a pull request with any of these:

- a runtime release, or the removal of one
- a licensing decision
- a rule that is new, changed or dropped
- a new look, or a new lesson form
- a new chapter that goes live

The pull request puts its question at the top, in plain words. It names the
owner's answer with the date before it is merged. An agent's message is not the
owner's answer.

**Everything else is merged without asking,** and the owner hears about it
afterwards. All of these must be true:

- The required checks are green on the commit that is merged.
- Somebody who did not write the change has reviewed that commit, and nothing
  that must be fixed is open.
- The change is within something that the owner has approved, and the pull
  request says what that is.

If it is not clear in which group a pull request belongs, ask the owner. The
report after the merge says what changed for a learner, and links the pull request.

A merge to `main` of a repository with a site also deploys that site, so these
rules cover the deploy. They change nothing about the
[licensing and source rules](licence-compliance-and-remediation.md), the
settings of a repository, or who may see it.

## Set up the repository

The setup script checks or sets the standard settings: squash merges only,
branches deleted on merge, secret scanning, a read-only workflow token, Pages
deployed from `main` by GitHub Actions, and a protected `main`. A protected
`main` needs a pull request, resolved conversations, an up-to-date branch and
the required check. Nobody bypasses it.

You need a terminal with `gh` and `jq`, signed in as an admin of the new
repository. A GitHub Codespace on this repository has both.

1. In a Codespace, replace the built-in token first. It covers only the
   repository the Codespace was opened on.

   ```bash
   unset GITHUB_TOKEN
   gh auth login -h github.com -p https -w
   ```

   Stay in the same terminal tab. A new tab gets the built-in token back.
2. From the root of this repository, see what differs. This changes nothing.

   ```bash
   ./platform/tools/repo-setup/repo-setup.sh check snowch-labs/my-lab --type course --checks lab
   ```

3. Preview the changes and read each line. This also changes nothing.

   ```bash
   ./platform/tools/repo-setup/repo-setup.sh apply snowch-labs/my-lab --type course --checks lab --dry-run
   ```

4. Apply. The script asks you to type the repository name. It ends by running
   `check` again. Every line should say OK.

   ```bash
   ./platform/tools/repo-setup/repo-setup.sh apply snowch-labs/my-lab --type course --checks lab
   ```

5. Sign out with `gh auth logout` and delete the Codespace.

`--checks lab` names the job in the starter's workflow. A course whose
workflow has a job named `course` leaves `--checks` out. The required check
must be the name of a job that runs on pull requests. A check that never runs
blocks every merge.

Two things can make a first run incomplete. Run `apply` again when they change.

- A repository with no commits has no `main`, so the script leaves the rule
  that protects it for later.
- While the repository is private, the visibility line says it differs, and
  GitHub may refuse the rules. The script never changes visibility.

For existing material use the [migration path](migrating-a-lab.md).
