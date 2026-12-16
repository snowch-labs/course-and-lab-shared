## Licences, build instructions and corresponding source

Base Linux and C development use the same base. The C supplement requires
the matching base source. Choose **complete** for a standalone source copy
covering both. Download the listed source archives directly without starting
Linux. GitHub's automatic repository snapshots omit packaged upstream inputs.

Compare each downloaded file with its SHA-256 below before extraction.
Extract each tar in its own empty directory with `tar -xf FILE`, then run
`sha256sum -c SHA256SUMS` inside that directory. Read NOTICE.txt, BUILD.txt,
INIT-NOTICES.txt, packages.json and libraries.json in the complete source.
Retain the original licences, notices, build scripts and the rights to
modify and replace libraries, relink and debug those modifications.

For Berkeley DB, Python's _dbm module and the SASL database plugin,
the complete download includes the descriptors and all source parts for
db5.3, python3.11 and cyrus-sasl2 under licences/c-dev/sources/.
Keep these source access instructions with downstream copies.

This product includes software developed by the NetBSD Foundation, Inc. and its contributors.
This product includes software developed by Bill Paul.
This product includes software developed by Computing Services at Carnegie Mellon University (http://www.cmu.edu/computing/).
This product includes software developed by Kungliga Tekniska Högskolan and its contributors.
The library contains software derived from the RSA Data Security, Inc. MD5 Message-Digest Algorithm.

Report missing sources or licence concerns privately to chsnow123@gmail.com.
