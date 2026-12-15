# GitHub Pages

The landing page at `/course-and-lab-shared/` links to seven guides and the
[UTF-8 exercise](../templates/minimal-lab/) at `lab/`. The site renders the
Markdown in docs and copies the starter directly. Edit the originals.

## Local verification

From the repository root use Linux, Node 22+, Python 3.10+ and Google Chrome
or set CHROMIUM to an absolute Chromium executable path.

```sh
set -eu
npm ci --prefix templates/minimal-lab/tests --ignore-scripts --no-audit --no-fund
npm ci --prefix pages --ignore-scripts --no-audit --no-fund
work=$(mktemp -d)
python3 pages/check.py "$work/web"
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$work/web"
```

Visit http://127.0.0.1:8000/course-and-lab-shared/ and follow **Try the UTF-8 lab**.
Check focus, reading order, theme and the transfer exercise before deployment.
The automated checks cover local links, fragment targets, narrow and desktop
viewports and the template's real browser tests. External GitHub links point
to the repository. The localhost link in the creation guide opens the reader's
own development server.

## Distribution review

Only the files listed in [SITE.sha256](SITE.sha256) ship. Original pages, styles,
guides and lab are copyright 2026 Christopher Snow under the [MIT licence](../LICENSE).
Both the site and the lab include that notice. No fonts, analytics, runtime archives,
test dependencies or external scripts ship.

Build tools stay on the runner. [Marked](https://github.com/markedjs/marked)
18.4.2 by MarkedJS and Christopher Jeffrey is MIT licensed with additional
Markdown attribution and terms in its package licence. The [lockfile](package-lock.json)
pins the npm tarball and integrity. The browser tests reuse the [starter's
test dependency](../templates/minimal-lab/REVIEW.md). GitHub's MIT-licensed
checkout, upload-pages-artifact (including upload-artifact) and deploy-pages
actions are pinned by commit in the [workflow](../.github/workflows/release-checks.yml)
or its pinned composite action.

For a planned change, inspect the output before updating any digest.

```sh
out=$(mktemp -d)/site
node pages/build.mjs "$out"
(cd "$out" && find . -type f | LC_ALL=C sort | xargs sha256sum) > "$out.sha256"
diff -u pages/SITE.sha256 "$out.sha256"
```

Review changed bytes, provenance, notices and the [licence checklist](../docs/licensing-checklist.md).
Update only reviewed entries and rerun verification. Keep the template inventory
independent. The Pages check compares both before and after browser testing.

## Deployment

After owner approval, select GitHub Actions as the Pages source, restrict the
github-pages environment to main and set the Actions repository variable
`PAGES_ENABLED` to `true`. Each subsequent push to main in the shared repository
deploys the preflight-tested directory to
https://snowch-labs.github.io/course-and-lab-shared/ after any environment approvals.
PRs only verify. No release job or token is needed. Check the published lab,
licence links and module loading on the live host. Disable the variable to stop
future deployments. To roll back, revert the site change and its inventory via
a reviewed PR and verify the replacement deployment.

## Browser Linux hosting

The complete rc.2 export exceeds the size limit for one Pages project.
[rc2-project](rc2-project/) is a standalone Actions project template for the
three sibling sites. Its workflow is inactive in this repository. Keep it
out of the shared site's HTML build. The terminal lives one directory below
its runtime, so two relative URLs are adjusted and the resulting six files
are checked against terminal.sha256. There are no other lesson changes.

### Deployment order

1. Create empty public repositories in snowch-labs named
   `v64-base-sources-0.1.0-rc.2`, `v64-c-sources-0.1.0-rc.2` and
   `v64-0.1.0-rc.2`. Use GitHub Actions as the Pages source. Restrict
   the github-pages environment to main. Confirm available bandwidth
   and responsibility for long-term source retention before launch.
2. For each source repository, export the same reviewed template from
   this checkout, including the hidden workflow. For example, in Bash
   with a fresh destination and the approved commit checked out, run

   ```bash
   set -euo pipefail
   dest=$(mktemp -d)
   git archive HEAD:pages/rc2-project | tar -x -C "$dest"
   git -C "$dest" init -b main
   git -C "$dest" add .
   git -C "$dest" diff --cached --check
   ```

   Check the licence and workflow pins. Commit and push to the intended
   empty repository. Wait for both source deployments to succeed. The
   pinned release and shared commit supply the actual content. No binary
   or source archives are committed to Git.
3. Repeat for the runtime repository. Before staging the runtime, its
   workflow downloads all 431 public source files and both checksum
   lists without credentials and checks their hashes. It then exercises
   the staged lab and, after deployment, repeats the exercise on Pages.
4. Verify the live notices and build instructions, both source trees and
   the terminal with a fresh browser. Do not merge public links before
   these checks pass. A failed post-deployment test does not roll back
   Pages. If the deployment is incomplete, unpublish the runtime and
   preserve source access while investigating.

Apply the [release notice](../platform/distribution/rc2/NOTICE.md) and
[licence checklist](../docs/licensing-checklist.md). Retain the release
archive. The deploy scripts use the shared project's MIT terms, GitHub's
pinned MIT actions and the existing locked test dependencies. No new
third-party material is included in the template.
