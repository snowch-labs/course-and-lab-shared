Browser Linux v64 RC.5 adds an optional conventional C development loader.
Use `site/loader.mjs` for session cancellation, optional compiler preparation
and verified initramfs selection. Existing callers can keep using
`site/profiles.mjs`. The base and C development guest bytes remain RC.4.
This release contains no snapshots, learner data or custom chapter images.

- [Offline bundle including source](https://github.com/snowch-labs/course-and-lab-shared/releases/download/v0.1.0-rc.5/complete-offline-release.tar) · SHA-256 `a02049a075830fe48ec46b17af2bbfdfbfb4179cac1456d2b4f35965b73a5fa2`
- [Complete corresponding source for both profiles](https://github.com/snowch-labs/course-and-lab-shared/releases/download/v0.1.0-rc.5/complete-corresponding-source.tar) · SHA-256 `4dc5efdfd57ab7acef0c90bc7fed82cd5a1d081812836f9ebd27b11b9a342acc`

Use the two files above. GitHub's generated repository archives omit guest
source. Extract each download separately, run `sha256sum -c SHA256SUMS`
in each directory and read the supplied README.md. The complete source
includes the intact guest source tar under rc4/ and new host sources under
rc5/. See site/index.html for notices, component licences, build directions
and the private reporting address. Physical tablet validation is pending.

## What stays opt-in

The course decides when to call `vm.prepareCompiler()`. Wait until the
first build for lazy loading. For a reviewed chapter image, supply
`initramfs: {path, bytes, sha256}` in the fourth argument to bootProfile.
Keep the original boot image for every other chapter. Never accept a
digest from the same untrusted download it is supposed to check.
Leave compilerEvents off with the bundled guest. Only a guest with the
ttyS2 protocol can use those hints.

RC.6 evaluation covers automatic chapter selection, compiler warm-up
defaults and prepared snapshots. These features need a separate review.
No saved RAM or restore entry point ships in the RC.5 loader.
