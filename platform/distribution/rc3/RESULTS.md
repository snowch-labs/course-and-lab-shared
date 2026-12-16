# Production integration evidence

Branch integration/v64-busybox-free starts at 1f0804b, the verified Bash
guest experiment. Only the private verification path may consume the
withdrawn intermediate. No public URL, release tag or approval exists for
this candidate.

The historical review rebuilt all five archive hashes from the untouched
rc.2 SHA-256 d4a0bf4d869dacc4edbff1065481b1fa1a72f31b7ff37e8c8a1a4913fb65882a.
All 25 correspondence tests passed with ASSETS and PREVIEW populated,
including full tar readback and local source-link checks. The original
archive is insufficient on its own. Keep the correction for prior recipients
separate. See [historical decisions](../../correspondence/ASSESSMENT.md).

Two clean guest builds verified 40 signed-index inputs and compared
identical. Three early boot and five Debian rejection tests passed. The
original C disk is unchanged. Both intermediate guest profiles booted
in Chromium. Console editing, timeout, recovery, restart and C exercises
passed. Base issued zero C requests. The sample used original course
fixtures and exercised no private lesson materials.

Remaining work includes end-to-end candidate verification, independent
review and the owner decisions listed in obligations.json.
