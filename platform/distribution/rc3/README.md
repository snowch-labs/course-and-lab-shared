# Private production build for Browser Linux 0.1.0-rc.3

The release verification job builds the pinned rc.2 intermediate twice,
verifies its historical source correction and then builds the two new
profiles twice. Only result2 is the candidate. Do not distribute intermediate
archives, historical previews or scratch sites. The old inputs still contain
BusyBox. The final runtime contains neither BusyBox nor static tini.
The original release scripts and the old experiment notes describe inputs.
The production steps here supersede their distribution instructions.

From the repository root run bash platform/distribution/ci/run.sh with the
environment used in the verification job. It uses the pinned Debian container
and discards private output. To repeat the final stages separately use an
absolute private scratch path, the verified rc.2 intermediate, the upstream
v64 Git checkout containing revision 0937c5b and the Debian amd64 toolchain
in ci/build.sh. Use the same Playwright installation via NODE_PATH.

```bash
set -eu
cd platform/distribution/rc3
bash history.sh "$ARCHIVE" "$UPSTREAM" "$WORK/history"
bash verify.sh "$ARCHIVE" "$WORK/history" "$WORK/cache" "$WORK/new"
```

The history step checks five original correction archives and a local site.
The successor uses the reviewed complete source input and the new guest
materials. Scripts under platform/experiments/musl-boot are pinned production
dependencies. The verified guest transformation removes static tini and both
BusyBox binaries and replaces the original init scripts. The C disk stays
byte-identical. The manifests, loader and source records have a new identity.

Extract complete-offline-release.tar in an empty directory. Serve the
extracted root only on loopback and open site/. Keep sources/ alongside
site/. The offline package contains the complete source once. The
standalone staging tree offers both smaller downloads as well. No release download domain or public hosting is configured. Always
link to the complete source for C. The separate C download depends on base.
Retain both directories together. See BUILD.txt for modification rights.

The assembly lock binds the reviewed output inventory, not legal approval.
A change requires inspecting the affected bytes, both builds and the rights
records before updating any pin. Do not auto-refresh the lock. See
platform/correspondence/ASSESSMENT.md for historical issues and RETENTION.md
for recovery. Independent legal and security review and owner approval
remain open. Do not transfer a decision from one release to another.

For a local source rebuild, use the checkout matching this inventory.
The archive includes guest sources, scripts, locks, the upstream inputs
and notices. The checkout supplies the historical correction test suite,
workflow files and expected output pin, which cannot pin its own contents.
Extract review/v64-source.tar and apply the patches in build/ when
rebuilding the emulator. See the individual upstream build configurations.
For local changes to the guest, adjust the development copies of the
input and output checks after inspecting the changes. Do not replace
production trust anchors. A modified distribution requires a new review.
