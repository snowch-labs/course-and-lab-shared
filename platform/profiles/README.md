# Modular Browser Linux profiles

Use this **local review build** to test profile selection with the published
[rc.2 inputs](../distribution/rc2/README.md). Public hosting of this layout
is pending a separate source-delivery review. The Pages workflow still ships
the existing guides and UTF-8 lab only.

| Choose | Disks mounted | Try in the guest |
| --- | --- | --- |
| `base` for a Linux shell | Debian base (17,620,992 bytes) | `cat /etc/os-release` |
| `c-dev` for C exercises | Same base plus C development (215,617,536 additional bytes) | `pkg-config --version` and compile a program with GCC |

The two manifests reference the same v64 emulator, firmware, kernel, initramfs
and base part URLs. The C manifest retains its rc.2 digest. Base omits the
second device entirely. The guest requests verified 256 KiB chunks on demand.
Disk sizes describe storage, not startup transfer. Both profiles use the
same 768 MiB memory setting. This does not address cold CPU boot time.

## Source correction review

The original rc.2 archive omits historical incorporated dependencies.
Do not distribute this runtime. The [correction build](../correspondence/README.md)
adds the 23 copyright records, corrected source projections, local notices,
build instructions and links to proposed versioned archives. Use that
build to assess the intended Pages experience. The tests below exercise
the pinned original payload and cross-check its inventory against those
projections. They do not establish legal approval or public availability.

## Local review

Run from the repository root with Python 3.11+, Node 22+, Chromium and a
private scratch directory. Obtain the complete [release archive](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.2).
Keep it outside Git. Run the following with its path set in `archive`.

```bash
set -eu
npm ci --prefix templates/minimal-lab/tests --ignore-scripts --no-audit --no-fund
export NODE_PATH="$PWD/templates/minimal-lab/tests/node_modules"
export CHROMIUM=/usr/bin/chromium
python3 -B platform/profiles/check.py "$archive"

work=$(mktemp -d)
root="$work/course-and-lab-shared/runtime/0.1.0-rc.2"
mkdir -p "$(dirname "$root")"
python3 -B platform/profiles/stage.py "$archive" "$root"
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$work"
```

Open the [local notices](http://127.0.0.1:8000/course-and-lab-shared/runtime/0.1.0-rc.2/).
For a local lab, copy the staged `profiles.mjs` into the trusted lab build
after verifying its SHA-256 against [rc2.lock.json](rc2.lock.json) from the
reviewed shared revision. Keep the MIT notice with the loader. Use a fixed
profile in the lesson. Start on learner request and handle failures visibly.

```js
import {bootProfile} from './profiles.mjs';

const root = '/course-and-lab-shared/runtime/0.1.0-rc.2/';
export async function start(showError) {
  try {
    return await bootProfile('c-dev', root, showError);
  } catch (error) {
    showError(error);
    throw error;
  }
}
```

The returned VM uses the existing serial and 9p interfaces. Wait for a
guest response before declaring readiness. Destroy the VM on teardown.
Keep a visible link to the runtime directory's licence and source index
beside the start control. Keep all labs on the same origin for these URLs.
A custom domain needs separate origin and access testing.

## Review gates

- The build verifies the independently pinned tar and every inventory entry,
  including Debian source packages. It reuses the repository's MIT chunk
  exporter and adapts the release's MIT loader for optional disk selection.
  Build inputs and upstream notices retain [their terms](../distribution/rc2/NOTICE.md).
  No new package dependency or runtime binary is checked in.
- The output inventory, loader and both manifests have reviewed SHA-256
  pins. CI exports twice, checks the two inventories, rejects damaged inputs
  and boots both profiles over real HTTP. This tests deterministic staging
  of existing binaries. The [protected release process](../distribution/RELEASE.md)
  still governs rebuilding and publishing binaries.
- The candidate occupies 259,345,337 bytes once for both profiles. Check
  the complete combined Pages budget including guides and older versions
  before any deployment. No live runtime path is reserved or deployed.
- The proposed index retains local notices, inventories and build materials.
  The payload-only view labels the original archive as incomplete.
  The correction preview shows separate source-only downloads. This differs from the approved sibling-directory exporter.
  Confirm equivalent access, applicable licence terms, download size,
  retention, ownership and unauthenticated availability before publication.
  Keep the original arrangement until explicitly approved. Moving to another
  host would still require the same review.
- Profiles currently select a tested subset of one release. Arbitrary
  combinations, independently upgraded layers and additional guests require
  compatibility tests and new provenance, licence and digest review.
