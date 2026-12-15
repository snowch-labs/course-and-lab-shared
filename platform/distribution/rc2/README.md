# Browser Linux v64 C • v0.1.0-rc.2

Private release candidate. No merge, deployment, release tag or upload is
part of these steps. See the [protected rc.2 workflow](../RELEASE.md) for separate publication controls.
This product includes software developed by the NetBSD Foundation, Inc. and its contributors.

## Prepare a lab site

Run the following from the shared repository root on a build machine.
Download the complete candidate to a private build directory or build
it below. Verify against the [reviewed archive hash](SHA256SUMS) obtained
independently of the downloaded file. Keep this pin in the lab build.

```sh
set -eu
rc=platform/distribution/rc2
c=platform/c-dev
tarfile="$work/v64-c-dev-0.1.0-rc.2.tar"
pin=$(cut -d' ' -f1 "$rc/SHA256SUMS")
python3 "$c/site_export.py" "$tarfile" "$pin" "$work/sites"
python3 -m http.server 8000 --bind 127.0.0.1 --directory "$work/sites"
```

The exporter rejects a different archive and requires a new destination.
Use a plain static origin with the following sibling paths. Serve all
three under one parent, either on a single large static host or as three
separate Pages project sites under the same organisation domain. Multiple
labs can share this one deployment. Preserve paths including case and
plus signs. Use static build artifacts, since some original source
archives exceed the Git file limit. Avoid Jekyll transformations.

| Directory | Bytes | Contents |
| --- | ---: | --- |
| v64-0.1.0-rc.2 | 259,392,250 | Runtime, loader, notices, licence texts, source index, checksums and build scripts |
| v64-base-sources-0.1.0-rc.2 | 466,805,925 | Corresponding base Debian source files |
| v64-c-sources-0.1.0-rc.2 | 655,250,850 | Corresponding C Debian source files |

Publish sources first, verify all links and retain all three sites while
the lab is available. Keep sources available on equivalent terms without
login, extra fees or a separate request. Display a visible **Licences,
build instructions and corresponding source** link to the runtime
directory's index.html next to the launch control. Retain the NetBSD
acknowledgement in relevant advertising. Preserve the ability to replace
and debug LGPL libraries. Consult [NOTICE.md](NOTICE.md) and review the
host's access, bandwidth, retention and use policies before deployment.
If sibling hosting is unavailable, choose another host or use the
complete offline archive. The runtime directory alone is incomplete.

## Start a guest

Vendor the exact runtime.mjs from the verified export in the trusted lab
build. Its SHA-256 is
`12f3edd4b9c69b257cae0da8b5628cf8e14a46c49833d498d445f45ec249ed63`.
Pin the manifest in lab code, independently of the asset server.
Use HTTPS or localhost, same-origin ordinary GETs, JavaScript MIME for
.mjs and a CSP that permits WebAssembly and verified blob modules.
No Range requests, service worker, custom response headers or browser
fetch from GitHub Releases are needed. A separate origin would need
CORS and independent testing. Never cache mutable content at these URLs.

```js
import {boot} from './vendor/runtime.mjs';

const manifest = new URL('/v64-0.1.0-rc.2/manifest.json', location.origin);
const digest = '096b47806949684bf87c0d9589738a8fdf05c945f2cc224a8aa34e391b26463a';
const report = error => { document.querySelector('#status').textContent = error.message; };
try {
  const vm = await boot(manifest, digest, report);
  let line = '';
  vm.add_listener('serial1-output-byte', byte => {
    if (byte === 10) {
      if (line === 'AGENT-READY') {
        vm.create_file('/lesson.tar.gz', lessonBytes)
          .then(() => { document.querySelector('#status').textContent = 'Files ready'; })
          .catch(report);
      }
      line = '';
    } else if (byte !== 13) line += String.fromCharCode(byte);
  });
  // The guest can read /mnt/host/lesson.tar.gz. Unpack trusted files in /tmp.
  // Retain vm in the lab session and call await vm.destroy() on exit.
} catch (error) {
  report(error);
}
```

Supply lessonBytes as a Uint8Array from the lab. The caller owns the
terminal, serial protocol, timeout and shutdown UI. See
[the runnable browser test](../../c-dev/static-smoke.cjs) for a full
command round trip. This headless profile uses one x86-64 CPU, 768 MiB
guest memory, no NIC, read-only base and C disks, and a per-VM 9p share.
Guest writes are ephemeral. Use separate instances for independent labs.
Avoid sensitive data. A privileged teaching guest is unsuitable for
untrusted workloads. Disk chunks are cached in memory for the VM session.
Budget extra RAM for them. Surface fatal errors and start a new guest
after fixing the host. Keep prior versions available to active sessions.

## Shared-library lessons on slow devices

For a library unit, optionally stage the trusted
[probe](../../c-dev/warm-library.sh) from the archive at
`build/platform/c-dev/warm-library.sh` through the same 9p bridge.
After AGENT-READY run `sh /mnt/host/warm-library.sh` once in that guest.
Wait for exit status 0 and WARM before launching a timed library exercise.
The probe uses a temporary directory and warms GCC with PIC, optimisation,
debugging information, archives and shared linking. Discard the guest
to reset the caches. Do not run the probe on every page visit. It costs
time and downloads additional disk parts. Show progress and cancellation.

In Chromium the unmodified Chapter 38 command reached the build but
timed out at the course's 60-second inner install deadline on a cold
toolchain. It passed after a representative shared build. A warm-up is
no guarantee on every device. Treat per-command deadlines and cold-device
testing as a separate migration requirement. Time spent loading tools
should be distinguishable from time spent running a learner program.

## Verify before activating a site

From the repository root, with the above server running, use Python
3.12+, Node 24, Playwright and Chromium. Install the locked test
dependency from platform/distribution/ci in an isolated directory and
set NODE_PATH to its node_modules. Set CHROMIUM to the Chromium executable
when using a system installation.

```sh
python3 "$rc/check_site.py" "$work/sites" http://127.0.0.1:8000/
node "$c/static-integrity.cjs"
node "$c/static-smoke.cjs" http://127.0.0.1:8000/v64-0.1.0-rc.2/ \
  096b47806949684bf87c0d9589738a8fdf05c945f2cc224a8aa34e391b26463a
```

The readback test downloads every file, including all source archives.
Run it once per staged version. The browser test uses an ordinary HTTP
server and rejects whole disk and Range requests. Optionally append a
local trusted tar.gz from an authorised course checkout containing the
lesson Makefile, tools and native tree at its root. It stays in the
test process and guest memory. Never add course inputs to this archive.
With a lesson tar supplied, set WARM_LIBRARY=1 to run the probe before
the exercise. Without that variable the test omits the probe. Both
paths first check pkg-config using a tiny shared library. Neither alters
lesson files, guest time or command deadlines.

## Rebuild privately

Use an empty absolute work directory outside Git, a verified unpacked
rc.1 base and the [signed Debian indices](../../c-dev/README.md#provenance-and-licence-review).
The archived rc.1 tar digest is
`40fe76f87d94506999a87a8f0d0e582fa6764f91bb2c2e29b957001e3483fc4f`.
Use absolute paths outside Git. Allow 7 GiB of scratch space plus
the input archive, cache and extracted base. Use the tools in NOTICE.md.
Run from the shared repository root with BASE, INDEX_DIR, CACHE and OUT
exported. BASE is the unpacked rc.1 root. CACHE may be empty. OUT must be
a new directory. Optionally set LESSON_TAR as described above. Run

```sh
bash platform/distribution/rc2/verify.sh
```

The verifier audits signed Debian metadata, rebuilds the C layer twice,
compares two complete archives against the independent pin and each other,
exports the three sites, verifies HTTP readback, rejects tampered content
and boots Chromium. Use the tar under "$OUT/1" as the candidate. It
reuses the pinned rc.1 firmware, guest and emulator. See NOTICE.md for
rebuilding those unchanged components separately.

Publication requires a separate manual run and owner approval. Never
repoint rc.1. Website deployment requires its own hosting decision.

## Local acceptance record

The candidate weighs 1,412,157,440 bytes. Two independently assembled
archives from two matching C builds were byte-identical, with 780
verified entries. The unchanged emulator, firmware and base were taken
from the verified rc.1 files. The signed Debian archive checks passed.
The new packages share the pkgconf 1.8.1-1 source descriptor and include
the original upstream tar and Debian diff archive. Their copyright records
are identical. The source contains ISC, BSD, X11 and GPL terms. Keep the
full notice and NetBSD acknowledgement. Hashes verify content identity.
They cannot grant permission for a new distribution arrangement.

Chromium 156.0.8078.79 used a real loopback HTTP server with service
workers blocked, no request interception and no Range requests. The
readback covered 1,669 objects and 767 links. Corruption tests rejected
a changed manifest and a damaged disk part. At readiness the VM had
requested 35 of 68 base parts and 2 of 823 C parts. The final test
requested 330 disk parts including boot, checks, warm-up and lesson.

Both pkgconf and pkg-config reported 1.8.1. The test compiled, linked and
ran a consumer using a staged .pc file. Unmodified lesson inputs from
C Foundry revision 280c4134abd2c26e450289fd1483c04cc3d24201 arrived via
virtio-9p. With WARM_LIBRARY=1, make example EXAMPLE=building-libraries-6
returned PASS library lesson 6: abi=1 value=18. The course is excluded
from the archive. Validate other lessons and learner hardware separately.
Only local HTTP hosting was tested. Production approval is pending.
