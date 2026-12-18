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
   reviewed initial baseline including the workflow. Protect main with PRs,
   blocked force pushes and deletions, resolved conversations and the required
   up-to-date **lab** check once it has run. Require independent review of
   licence records, hashes and changes to CI. Use a branch for subsequent work.
4. Before delivery complete [acceptance](lab-acceptance.md) on the actual site
   path. Obtain separate deployment approval. A template copy does not inherit
   future fixes. Compare SHARED_REVISION with the next reviewed shared commit
   and port changes with tests in a PR.

For existing material use the [migration path](migrating-a-lab.md).
