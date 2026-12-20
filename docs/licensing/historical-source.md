# Browser Linux source correction for earlier recipients

**The original runtime downloads remain withdrawn.** On 18 December 2026
we published a source correction on both original release pages.
Choose [rc.1](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.1)
or [rc.2](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.2).
Both pages provide the same two files. You can also
[report missing source or a concern](../licence-compliance-and-remediation.md#report-a-concern).
You do not need to launch Linux, disclose personal details publicly or
supply a copy of the archive. Mirror and course maintainers should pause
redistribution and retain their original version records.

## Identify your copy

| Original archive | SHA-256 |
|---|---|
| v64-c-dev-0.1.0-rc.1.tar | `40fe76f87d94506999a87a8f0d0e582fa6764f91bb2c2e29b957001e3483fc4f` |
| v64-c-dev-0.1.0-rc.2.tar | `d4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a` |

Both releases contain the same boot, base and optional infrastructure
images. The C development disks differ. The original archives supplied
glibc 2.36-9+deb12u15. Static BusyBox used u14 and static tini used u12.
The proposed download adds both historical revisions and preserves u15.
It includes the 21 additional source sets named in runc's Debian
Built-Using field. This conservative inclusion does not imply that
every build tool was embedded in runc.

## Download and verify the correction

Download **v64-0.1.0-rc.2-sources.1.tar** and **SHA256SUMS**.
The tar covers both versions despite the rc.2 filename. GitHub's
automatic ZIP and tar.gz snapshots omit the bundled upstream sources.
The [reviewed checksum file](../../platform/corrections/expected.sha256)
identifies the tar. This package contains 863,825,920 bytes. It includes
original package and source records, Debian packaging and patches,
emulator and firmware sources, notices, build scripts and relinking
instructions. It contains no runnable Browser Linux release.

Compare the external checksum file
against the independently reviewed copy. From an empty directory
containing just the two verified downloads run

```sh
sha256sum -c SHA256SUMS
mkdir extracted
tar -xf v64-0.1.0-rc.2-sources.1.tar -C extracted
cd extracted
sha256sum -c SHA256SUMS
```

Read [READ-ME.txt](../../platform/corrections/READ-ME.txt) first. The
top-level paths match rc.2. For rc.1 use the seven replacements in
`rc1/` and follow the original version inventory. Keep the additional
materials for both versions. The original inventories identify withdrawn
files. They serve a different purpose from the new internal checksums.
Preserve copyright notices and the ability to modify, relink and debug
changes to covered libraries.
