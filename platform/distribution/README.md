# Offline v64 distribution review

**Publication is on hold.** This tool creates a local tar archive for
review. It has no upload or deployment step. The legacy guest builder's
raw output is insufficient for distribution. See [the notice](NOTICE.md)
for component scope, source access, build instructions and outstanding
rights checks.

The inventory covers the Debian amd64 base, DNS and GPU infrastructure
disks and the pinned v64 emulator. Each file, including source materials,
has a reviewed SHA-256 in [review.sha256](review.sha256). The inventory
is specific to one candidate. Changing a dependency, patch or licence
requires a new review. Never refresh hashes just to bypass a failure.

## Check a candidate

From this directory use Python 3.12 and a trusted checkout.

```sh
python3 -m unittest test_bundle
python3 bundle.py verify /path/to/candidate.tar
```

Verification reads the archive without extracting it. It checks every
listed file, rejects missing, duplicate and unknown members and compares
the embedded checksum list with this checkout. Keep the entire archive
private until the release decision is recorded. The checksum list by
itself conveys no permission to distribute.

## Assemble the reviewed inputs

The reviewed build files are included in [build/platform](build/platform).
A shallow checkout is sufficient. The root MIT licence and local build
inputs must match the inventory. The emulator manifest comes from the
reviewed patch set here. Upstream BSD terms accompany the patches.

Supply three local directories outside Git.

- `REVIEW` contains the approved Debian notice, source and licence files
  listed under `licences/` in the inventory, with that prefix removed.
  The packager derives Zstandard's embedded notices directly from the
  v64 source. The private review directory is required for assembly. The
  Slurm legal files are drawn directly from its hash-checked tarball.
- `GUEST` contains the matching amd64 kernel, boot image, three disks
  and guest manifest.
- `V64` is the emulator build work directory containing `out/` and
  the patched source in `v64/`. The staged firmware comes exclusively
  from a fresh offline source build. See [firmware prerequisites](NOTICE.md#reproduction-and-review).
  Both ROMs must match their independently reproduced hashes.

```sh
python3 bundle.py stage --review "$REVIEW" --guest "$GUEST" --v64 "$V64" "$OUT/candidate.tar"
```

Use a fresh output path outside the repository. The archive is written
only after verification. Files outside the inventory are never packaged.
This protects this workflow only. A separate deployment system must also
enforce the publication hold and verify the exact artifact before use.


## Check offline delivery

Verify the candidate against this checkout before extracting into an empty
private directory. Open `index.html` directly from that directory. The index
lists every notice, source part and build file. Verification checks the
index against the reviewed inventory and rejects external, duplicate or
missing links. Check local file access again after copying the archive.

Run `python3 build/firmware.py` inside the extracted directory to reproduce
both ROMs. Use the distribution manifest under `licences/emulator/` when
testing the assembled runtime. Existing saved states need regeneration
because the firmware hashes changed.

This review covers the offline candidate only. The repository has no binary
publishing workflow. A code merge keeps publication on hold.

## Review evidence for this revision

Two independently staged archives matched SHA-256
`c20accac4bb0364245406f41b2e356cb0974c2910160699ba187e4f9c3e7e75e`.
The 499 pinned files include the two source-built firmware images. An
additional build from the extracted archive reproduced both ROMs. The
384 MiB v64 guest passed ten harness checks including Slurm job completion
before and after restoring a snapshot made with the new firmware.

The extracted inventory matched all 121 package records, 84 Debian source
descriptors and their archive parts. A file URL reader verified the bytes
at all 485 links. The file URL check uses a local reader.
It does not establish access in managed browsers. No hosted delivery or
physical device was tested. Where local HTML is disabled, use NOTICE.md
and the inventory CSV in the unpacked directory.
