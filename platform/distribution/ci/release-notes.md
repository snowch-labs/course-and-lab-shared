An offline release candidate for lab developers. The single tar contains the v64 emulator and firmware, Debian amd64 base, C development tools, DNS and GPU infrastructure disks, build instructions, notices and matching Debian sources. No CUDA runtime, learner files or saved VM states are included.

**Download both `v64-c-dev-0.1.0-rc.2.tar` and `SHA256SUMS`** under Assets. GitHub's automatically generated source archives contain the repository only. Allow about 2.7 GiB to download and unpack.

```sh
sha256sum -c SHA256SUMS
mkdir v64-offline
tar -xf v64-c-dev-0.1.0-rc.2.tar -C v64-offline
cd v64-offline
sha256sum --quiet -c SHA256SUMS
```

Expected tar SHA-256
`d4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a`

Open `index.html` for the offline licence and source index. Read `NOTICE.md` for build instructions and the package-to-source inventories. Keep the full archive available alongside any copies. Components retain their individual terms. This version adds pkg-config and pkgconf 1.8.1. This product includes software developed by the NetBSD Foundation, Inc. and its contributors.

The optional static exporter produces a runtime site and two corresponding source sites. Keep the three together with visible licence and source links. Review source availability and hosting before deployment. No site is deployed by this release.

For isolated C exercises attach `runtime/guest/base.sqfs` and `runtime/guest/c-dev.sqfs`. Cold builds can exceed short lesson deadlines. See `NOTICE.md` for the optional library warm-up. Keep the guest isolated from sensitive files and untrusted networks.
