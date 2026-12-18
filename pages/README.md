# GitHub Pages

The landing page at `/course-and-lab-shared/` links to nine guides, the [Browser Linux demo](linux/) at `linux/` and the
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

The [interface inventory](SITE.sha256) pins the static site before runtime assembly. Original pages, styles,
guides and lab are copyright 2026 Christopher Snow under the [MIT licence](../LICENSE).
Both the site and the lab include that notice. No fonts, analytics, test dependencies or external scripts ship.

### Linux rc.4

[Assembly](rc4.py) downloads both files from the [rc.4 release](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.4)
without credentials. Allow 4 GB of scratch space. For local checks with
both tar files already on disk, pass their directory as the second
argument to check.py. All paths require the same pinned sizes and hashes.
CI verifies the embedded and standalone source and the runtime inventories.

The only launch profile is c-dev. The launcher uses the existing MIT
[guest protocol](../templates/browser-linux/site/guest.mjs). The runtime
comes from the pinned bundle with unmodified guest code, Bash, GCC,
emulator, loader, notices and firmware. It needs a current browser with
WebAssembly, Web Crypto and gzip DecompressionStream. Each launch checks
source availability before boot. The loader verifies the packs, unpacks
the boot and compiler data and checks disk blocks. To fit the 1 GiB limit
the exporter removes only duplicate disk blocks after comparing each with
the corresponding bytes inside those packs. All other blocks remain
available on demand. A missing pack can prevent boot or compilation.
The exporter updates site/index.html for the compressed same-origin source
link and regenerates the site file inventory. The release archives stay
unchanged. Use the original offline bundle for an independent runtime.

Before deployment verify keyboard access and the gzip download, unpack
it and check the tar digest against the release. After deployment repeat
these checks at the public URL and run `node pages/linux-test.cjs https://snowch-labs.github.io/course-and-lab-shared/`.
Recheck weekly and after moves. On failure stop affected delivery immediately
by unpublishing the deployment, keep release source available and follow
the [incident procedure](../docs/licence-compliance-and-remediation.md).
Disabling future deployments alone leaves the current site live.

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

The Pages exporter also groups the terms index and adds a responsive
Rust reading view alongside the unmodified original. It verifies terms.sha256
again after rendering. The interface stylesheet is covered by SITE.sha256.
Run the narrow viewport checks with the disclosure panels open.

The Linux example uses the [shared touch terminal](../platform/shell/README.md#touch-terminal-for-browser-linux).
Check the command toolbar at phone and tablet widths with the software
keyboard open. Verify a draft survives history navigation, choose hello.c
from Tab matches after compiling and interrupt sleep with Ctrl+C. Read
hello.c again to check the session survived. Check Copy and the manual
selection fallback, then exit the expanded terminal and reset the guest.

The [shared editor](../platform/shell/README.md#touch-code-editor) operates
before Linux starts. Check phone and tablet widths, selected-line indentation,
undo after restoring the example, keyboard exit, copy, bracket matching and
line numbers after scrolling. Compile an edited program in the Wasm guest.
Physical devices are needed to validate virtual keyboard placement.
