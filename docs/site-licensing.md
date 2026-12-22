# Licences and source access

## What you can use today

The guides and the UTF-8 lab are original project work under the
[MIT licence](../LICENSE). Keep the copyright and permission notice when
copying them. The [lab source](../templates/minimal-lab/site/) includes the
HTML, styles, JavaScript and licence used by the live exercise.
The [site inventory](../pages/SITE.sha256) lists the files and their SHA-256
values. See the [build instructions](../pages/README.md) to verify a copy.

Third-party works retain their own terms. Before adapting material for a
course, use the [licence checklist](licensing-checklist.md).

## Linux in the demo

The [Linux demo](https://snowch-labs.github.io/course-and-lab-shared/linux/)
starts runtime-linux v0.2.0-rc.2. The demo loads it from that runtime's own
site, not from this site. The older runtime below shares most of its files.
The demo page lists its notices, licences and
every source file under **Source and licences**, before Linux starts. Those
links lead to the runtime's own release. The MIT site licence covers the interface. Individual guest and
emulator terms still apply.

## Earlier runtime: shared v0.1.0-rc.4

The demo used this runtime before. This site still serves its files, so
its notices and source stay here too.

[Download rc.4 source (gzip, about 754 MiB)](https://snowch-labs.github.io/course-and-lab-shared/linux/complete-corresponding-source.tar.gz)
or [browse notices and build instructions](https://snowch-labs.github.io/course-and-lab-shared/linux/site/index.html)
without starting Linux.
Decompress the download before comparing its SHA-256 with the release tar
digest. Its compressed copy expands to the same tar as the versioned
release. See the local runtime notice, package lists, build instructions
and licence texts linked from the notices page.
See [Pages assembly and verification](../pages/README.md).

For rc.1 or rc.2, [identify your version and check the correction status](licensing/historical-source.md).
Source is offered as a download beside each release. If you cannot find
the source for a release you received,
[report it](licence-compliance-and-remediation.md#report-a-concern).
Include the version or original download address if you have it.
Use the private contact for personal information. A later build cannot
supply matching source for a different version automatically.

## How we review a distribution

For each profile, compare the shipped files with their package versions,
licences, notices, build inputs and source archives. Check incorporated
code as well as the package name. For example, a statically linked library
can differ from the version installed on the same guest.

Before offering binaries, verify that people can obtain the matching
source without signing in or starting a guest. Review the intended hosting
arrangement, library replacement rights and downstream responsibilities.
A reproducible build shows that the bytes match. It does not settle
redistribution rights.

See the [licence compliance and remediation policy](licence-compliance-and-remediation.md)
for how maintainers respond to problems and decide whether distribution
can resume.
