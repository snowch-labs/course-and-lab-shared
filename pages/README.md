# GitHub Pages

The landing page at `/course-and-lab-shared/` links to nine guides and the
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
viewports and the template's real browser tests. The licensing policy links to the private email contact, GNU licence texts and the kernel enforcement statement. External GitHub links point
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
