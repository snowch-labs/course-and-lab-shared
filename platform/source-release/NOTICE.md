# Corresponding source for Browser Linux v64 rc.1 and rc.2

Both earlier runtime downloads remain withdrawn. This correction covers
both versions, including the two historical GNU C Library revisions used
by static BusyBox and tini, the source sets listed by Debian for runc,
licences, build scripts and relinking instructions.

Download **v64-0.1.0-rc.2-sources.1.tar** and **SHA256SUMS** below.
GitHub's automatic repository archives omit the packaged upstream sources.
The correction tar is 863,825,920 bytes. Its SHA-256 is
`851ce564d208a5199b149a37252e5d094ec515d8866a22f198315e87173c541e`.

In an empty directory with those two files, run

```sh
sha256sum -c SHA256SUMS
mkdir source
tar -xf v64-0.1.0-rc.2-sources.1.tar -C source
cd source
sha256sum -c SHA256SUMS
```

Read READ-ME.txt and review/NOTICE.txt. For rc.1 follow the version-specific
instructions for the seven replacement files in rc1/. Keep the library
notices and rights to modify, relink and debug library changes.

This product includes software developed by the NetBSD Foundation, Inc. and its contributors.
This product includes software developed by Bill Paul.
This product includes software developed by Computing Services at Carnegie Mellon University (http://www.cmu.edu/computing/).
This product includes software developed by Kungliga Tekniska Högskolan and its contributors.
The library contains software derived from the RSA Data Security, Inc. MD5 Message-Digest Algorithm.

For missing source or licence concerns, contact chsnow123@gmail.com privately.
