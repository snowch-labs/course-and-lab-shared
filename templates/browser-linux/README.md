# From C source to executable

Learn why saving C text and replacing a compiled program are two different
operations. Familiarity with a text editor is enough. The example runs a real
v64 Linux guest and GCC. No local compiler or cloud VM is required.

## Run on localhost

Use a checkout of this shared repository, Python 3.11+, GNU coreutils, curl
and a current desktop Chromium browser. Allow about 3 GB for the archive
and sites combined, plus memory for the browser and a 768 MiB guest.
From the repository root in Bash, run the following.

```bash
set -eu
work=$(mktemp -d)
archive=v64-c-dev-0.1.0-rc.2.tar
curl --fail --location --retry 3 --output "$work/$archive" \
  "https://github.com/snowch-labs/course-and-lab-shared/releases/download/v0.1.0-rc.2/$archive"
python3 templates/browser-linux/prepare.py "$work/$archive" "$work/sites"
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$work/sites"
```

Open [the terminal lesson](http://127.0.0.1:8000/terminal/). Choose **Start
Browser Linux**. The first boot and first compile can each take minutes.
Inspect the file with `cat hello.c`, then use the compile and run buttons.
Change the message, save to Linux and run the existing executable before
rebuilding. Explain the two outputs. Try another message without the buttons.

The line-oriented terminal runs one trusted command per submission via the
guest agent. Use `cd subdir && pwd` for multi-step commands. Shell variables
and working directory changes end with that command. Files persist in guest RAM.
There is no interactive stdin, full-screen terminal or live output stream.
Use small outputs and files. Commands run as root with a guest timeout of
480 seconds. Stop resets the machine. Edits remain in the browser when local
storage is available. Do not enter private data or run untrusted code.
Stop the local web server with Ctrl+C.

## Adapt and verify

Keep a record of the shared commit. Adapt the text, expected result and
browser assertions together. Use a unique storage key for each new lesson.
Follow [onboarding](../../docs/creating-a-lab.md), [acceptance](../../docs/lab-acceptance.md)
and [licence review](../../docs/licensing-checklist.md). Review the flat site
inventory with `(cd templates/browser-linux/site && LC_ALL=C sha256sum *)`
and compare it with [SITE.sha256](SITE.sha256). Review rights before changing pins.

For the same test as CI, use Node 22+, npm and Chrome on Linux. From the same
shell after stopping the server, choose a fresh output path. Set CHROMIUM
to an absolute Chromium executable if Chrome is outside /usr/bin/google-chrome.

```bash
npm ci --prefix templates/minimal-lab/tests --ignore-scripts --no-audit --no-fund
export NODE_PATH="$PWD/templates/minimal-lab/tests/node_modules"
python3 templates/browser-linux/prepare.py --test "$work/$archive" "$work/test-sites"
```

The test uses plain HTTP with no request interception. Check keyboard focus,
progress announcements, low-memory recovery and learning transfer with people
before recommending this lesson for a course.

## Distribution boundary

Original lesson and test files are copyright 2026 Christopher Snow under the
[MIT licence](site/LICENSE). The [test tools](../minimal-lab/REVIEW.md) stay off
the site. The [rc.2 export](../../platform/distribution/rc2/README.md) checks
the pinned tar digest before extracting. The lesson vendors its verified loader.
The guest independently verifies its manifest, boot files and on-demand chunks.

This product includes software developed by the NetBSD Foundation, Inc. and its contributors.

The [runtime obligations](../../platform/distribution/rc2/NOTICE.md) apply
separately. Keep all four sibling directories. Preserve the two source sites,
runtime notices, build scripts and visible source link. Never serve the runtime
alone. Public hosting requires separate owner approval, source retention,
capacity and access checks. This example is excluded from the public Pages
artifact. CI does not upload the archive, the exported sites or any binaries.
