# Browser Linux v0.1.0-rc.5

This conventional release adds an opt-in C development loader for v64.
The two guest profiles, kernel, disks, firmware, emulator, packs and
legacy profiles.mjs are unchanged from RC.4. Existing callers can keep
using profiles.mjs. The machine format still identifies itself as RC.4.
No snapshot, new guest binary, course content or student data ships here.

## Use the C development loader

Extract complete-offline-release.tar into an empty directory. Run
`sha256sum -c SHA256SUMS` there. Keep site/ and sources/ together.
Serve that directory over loopback HTTP or trusted HTTPS. Offer the
source link, notices and licence texts from site/index.html before boot.
Review any redistribution and changes to hosting separately.

From a page in site/, use the following module code. Pass an error
handler that reports guest failure to the learner. On failure, discard
the session and let the learner retry with a new controller.

```js
import {bootProfile} from './loader.mjs';
import {connect} from './guest.mjs';
const controller = new AbortController();
const vm = await bootProfile('c-dev', './', console.error, {signal: controller.signal});
const guest = connect(vm);
try {
  await guest.ready;
  await vm.prepareCompiler();
  console.log(await guest.run('gcc --version'));
} finally {
  await guest.close();
}
```

Use one VM per session and one request at a time. Keep it across lessons
if appropriate. Compiler packs load on demand. Missing optional packs
fall back to verified disk reads. A hash failure ends the attempt.
The loader exposes vm.sessionSignal for cleanup. Abort the controller
to cancel boot. Use a secure context with Web Crypto and WebAssembly.

Only a compatible custom guest can use compilerEvents and the ttyS2
hints in compiler-channel.mjs. Leave them off with the supplied machine.
An optional trusted initramfs descriptor takes a simple .cpio filename
in path, a byte count in bytes and a lowercase SHA-256 in sha256.
The source includes overlay.py for lab authors. No custom image is
approved by this release. Check rights, notices, source and relinking
for any such image before offering it. Physical tablet performance
remains unverified.

## Reproduce the archives

Extract complete-corresponding-source.tar into a separate empty
directory and verify SHA256SUMS there. The rc4/ directory contains the
entire original complete-corresponding-source.tar for both guest profiles.
Extract that inner tar separately, verify its SHA256SUMS and follow its
BUILD.txt for the guest rebuild, source packages and replacement steps.
Retain every component notice, exception and debugging right. See
site/NOTICE.txt for credits and the private reporting contact.

The rc5/ directory contains the MIT host sources and packaging script.
With Python 3.11+ and GNU tar on Linux, place both original RC.4 tars
from https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.4
in an input directory. The original offline tar can also be rebuilt
from the guest sources above. Run `python3 rc5/build.py INPUT NEW_OUTPUT`
from the extracted source root. The script checks both input digests
and the embedded source before rebuilding the two RC.5 archives. Compare
both outputs to the release checksums. This assembly reuses the reviewed
guest binaries. It does not recompile the kernel or toolchain.
