An offline release candidate for lab developers. The single tar contains the v64 emulator and firmware, Debian amd64 base, C development tools, DNS and GPU infrastructure disks, build instructions, notices and matching Debian sources. No CUDA runtime, learner files or saved VM states are included.

**Download both `v64-c-dev-0.1.0-rc.1.tar` and `SHA256SUMS`** under Assets. GitHub's automatically generated source archives contain the repository only. Allow about 2.7 GiB to download and unpack.

```sh
sha256sum -c SHA256SUMS
mkdir v64-offline
tar -xf v64-c-dev-0.1.0-rc.1.tar -C v64-offline
cd v64-offline
sha256sum --quiet -c SHA256SUMS
```

Expected tar SHA-256
`40fe76f87d94506999a87a8f0d0e582fa6764f91bb2c2e29b957001e3483fc4f`

Open `index.html` for the offline licence and source index. Read `NOTICE.md` for build instructions and the package-to-source inventories. Keep the full archive available alongside any copies. Components retain their individual terms. This release covers offline delivery. Review source access separately before embedding the binaries in a hosted course.

For C exercises attach `runtime/guest/base.sqfs` and `runtime/guest/c-dev.sqfs` to the v64 machine. Use the runtime firmware supplied here. The guest is for isolated lab use. Do not connect it to sensitive files or untrusted networks.

[Build revision](https://github.com/snowch-labs/course-and-lab-shared/tree/c078e4ed06b0e339dbe14540a4de90c58d652828)
