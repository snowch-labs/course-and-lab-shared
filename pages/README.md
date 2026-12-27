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

### Linux demo

The demo at `linux/` is a consumer under the [runtime release contract](../docs/design/runtime-release-contract.md).
[runtime.json](../runtime.json) pins one runtime-linux release by tag, commit and inventory SHA-256.
The build copies it to the site root. The page opens that release's own frame, on runtime-linux's
Pages site, through the [shared shell](../platform/shell/README.md). The demo loads it from there,
not from this site. The older runtime below shares most of its files.

The demo's scripts and styles, with unchanged copies of the shell files it uses, go into one folder,
`linux/<version>/`. The build names it after their content. Browsers keep these files for 10 minutes, so
with fixed addresses a reload after a deploy could run the new page with the old script.
check.py follows every file the built page names, and what those files name in turn. It fails when
one is missing, or when a copied file is never used.

The warnings "Use trusted code only" and "Keep secrets out of the guest" are at the start of the
page's source block, which is one closed line. The introduction shows them in plain sight at the
first start. Raise `introVersion` in [linux.mjs](linux/linux.mjs) when its text changes, so that a
returning reader sees it once more.

[runtime_pin.py](runtime_pin.py) runs the contract's course checks. It asks for the "Source and licences"
link right after a row of buttons with a Run button in it. It knows a button by its name only and cannot tell
which Run button is the main one, or whether the row fits. So each course needs a browser test of its own. The
[demo runtime workflow](../.github/workflows/demo-runtime.yml) runs them on each pull request, weekly, and
before each deploy. Weekly and before a deploy it downloads every source file in full. A download that is
cut short is tried again, five times in all. "Cut short" in its message means the file was not compared.
"Not the listed bytes" means a complete file differs.

check.py downloads the pinned release's offline archive (1.1 GB), checks it and unpacks the version
folder beside the site for the browser test. [serve.cjs](serve.cjs) serves both on one local HTTPS
server and points Chrome's name lookup at it. The page, the pin and the runtime then run unchanged
at their real addresses, fast start included. To run only this test:

```sh
work=$(mktemp -d)
node pages/build.mjs "$work/site"
python3 pages/runtime_pin.py runtime "$work/runtime"
node pages/linux-test.cjs "$work/site" "$work/runtime"
```

To move the pin, change runtime.json and `ARCHIVE` in [linux.mjs](linux/linux.mjs), then rewrite the
page's source block:

```sh
python3 pages/runtime_pin.py release "$work/lists"
python3 pages/runtime_pin.py fill "$work/lists"
python3 pages/runtime_pin.py archive
```

After a deploy run `node pages/linux-test.cjs --live`.

### Test page for the simulated GPU

`linux/gpu-check.html` answers one question: does the simulated GPU of the pinned runtime work on this
phone, tablet or computer? One button starts Linux, adds the `gpu` files, then builds and runs three small
programs. The reader can copy the result. The page sends nothing. No other page links to it, and it asks
search engines to leave it out.

It has no introduction, so its script shows the two warnings beside the button. Its source block is
filled and checked with the demo's, by the commands above. If the browser ends the tab for lack of memory,
the page says at which step when it opens again.

`node pages/gpu-check-test.cjs "$work/site" "$work/runtime"` runs it in a phone-sized Chrome. That shows
that the page works. Only a real device shows whether the device can do it.

### Linux rc.4

The demo no longer loads shared v0.1.0-rc.4. The site still serves that runtime, its notices and its
source until the owner records its [retirement](../docs/licensing/decisions.md#linux-demo-on-a-pinned-runtime).

[Assembly](rc4.py) downloads both files from the [rc.4 release](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.4)
without credentials. Allow 6 GB of scratch space for the whole check. For local checks with
both tar files already on disk, pass their directory as the second
argument to check.py. A third argument names a directory that runtime_pin.py runtime wrote.
All paths require the same pinned sizes and hashes.
CI verifies the embedded and standalone source and the runtime inventories.

To fit the 1 GiB limit the exporter removes only duplicate disk blocks after comparing each with
the corresponding bytes inside the packs. All other blocks remain available.
The exporter updates site/index.html for the compressed same-origin source
link and regenerates the site file inventory. The release archives stay
unchanged. Use the original offline bundle for an independent runtime.

While rc.4 is served, verify keyboard access and the gzip download before
a deployment, unpack it and check the tar digest against the release. Repeat
these checks at the public URL after deployment, weekly and after moves. No workflow runs
the weekly check. On failure stop affected delivery immediately
by unpublishing the deployment, keep release source available and follow
the [incident procedure](../docs/licence-compliance-and-remediation.md).
Disabling future deployments alone leaves the current site live.

Build tools stay on the runner. [Marked](https://github.com/markedjs/marked)
18.4.2 by MarkedJS and Christopher Jeffrey is MIT licensed with additional
Markdown attribution and terms in its package licence. The [lockfile](package-lock.json)
pins the npm tarball and integrity. The runtime checks are adapted from C Foundry under the same MIT licence. The browser tests reuse the [starter's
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
from Tab matches after compiling. The pinned runtime cannot interrupt a
program, so there is no Ctrl+C key: a command stops after 60 seconds. Check Copy and the manual
selection fallback, then exit the expanded terminal and reset the guest.

The [shared editor](../platform/shell/README.md#touch-code-editor) operates
before Linux starts. Check phone and tablet widths, selected-line indentation,
undo after restoring the example, keyboard exit, copy, bracket matching and
line numbers after scrolling. Compile an edited program in the Wasm guest.
Physical devices are needed to validate virtual keyboard placement.
