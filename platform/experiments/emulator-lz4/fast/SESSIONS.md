# Cancellable Fast sessions

This private experiment targets interrupted startup and reuse across lessons.
The existing Fast loader, inventories, kernel, v64 core and disks stay
unchanged. The additional loader uses the same reviewed machine settings,
decompression and disk protocol. It holds verified blocks in one guest
closure. It stores no learner state, snapshots or persistent cache.
Do not substitute this loader under an old hash or publish the test tree.

## Course integration

Keep the loader pin with the course build. Verify the exact bytes before
import, just as for the earlier loader. The machine adapter receives a
signal and a failure callback. A minimal boot sequence follows.

```js
async function boot({signal, crash, stage}) {
  stage('Checking Linux files…', 'starting');
  const vm = await loader.bootProfile('c-dev', runtimeDirectory, crash, {signal});
  stage('Starting Linux…', 'starting');
  await waitForPrompt(vm, signal);
  stage('Loading course files and C tools…', 'starting');
  await Promise.all([mountCourse(vm, signal), vm.prepareCompiler()]);
  signal.throwIfAborted();
  return vm;
}
```

Use a new machine adapter per boot. This example assumes a verified
`loader`, a static `runtimeDirectory` ending with a slash, and course
implementations of `waitForPrompt` and `mountCourse`. Bound startup and
commands with the runner timeout. The resolved boot promise provides an
emulator handle. Only signal readiness once the prompt, course setup and
required preparation all succeed. Use the [shared recipe API](../../../shell/README.md#prepare-fixed-lesson-dependencies-on-a-machine)
for fixed lesson dependencies. Do not pre-execute learner code.

- Base boots fetch no C data and expose no compiler preparation method.
  The C profile loads the boot working set and fetches compiler bundles
  only on explicit preparation. Concurrent calls share a promise per guest.
- The loader checks the pinned profile before scheduling independent boot
  transfers. It caps decoded bodies at expected lengths, verifies hashes
  before use and checks individual blocks inside authenticated bundles.
  Missing optional bundles with HTTP 404, 408, 429, 502, 503 or 504 and
  browsers lacking gzip stream support use verified demand reads.
  Redirects, malformed bytes and other failures stop the attempt.
- Owner cancellation aborts pending network work and prevents late disk
  callbacks. Browser compilation and hashing already in progress may finish.
  Stop cancels a queued Run. Do not silently replay a program. Keep drafts
  outside Linux and let the learner choose when to try again. Release by
  aborting the machine signal or calling `vm.destroy()`. Repeat cleanup is
  safe. Fresh sessions recheck every input and rebuild the lesson library.
- Same-origin scripts still share the page's trust boundary. A marker test
  demonstrates separate guest filesystems, not security against hostile
  code. Two live guests also consume more memory than one. Do not infer
  tablet capacity from desktop Chromium.

## Repeat privately

Use the [Fast setup](REPRODUCE.md) for the existing pinned build inputs.
Set RUNTIME to the separately authorised owner runtime tree whose receipt
SHA-256 is `25bbae3215e9a134e7a845d4ee97f3c76a25f8d753911bdd17c4291834a2049e`.
Use Node 22+, the local Playwright package and CHROMIUM. Run from this
directory with a new private scratch directory outside the repository.

```sh
set -eu
umask 077
python3 -B session.py "$OUT/first.mjs"
python3 -B session.py "$OUT/second.mjs"
cmp "$OUT/first.mjs" "$OUT/second.mjs"
node sessions.cjs "$OUT/first.mjs"
```

The loader SHA-256 is
`e08856bad278070c17e9745adc65bda74c1ebca11d63083fbca8a3036a644b88`.
The assembler checks both the reviewed Fast inventory and the derived
loader. The browser fixture serves only verified inputs on ephemeral
loopback HTTP. It deliberately responds with broken data for negative
tests. No browser interception or external service is involved.

The Chromium test covers a stalled transfer, redirect, truncated and
oversized responses, altered manifest, tampered pack and demand block,
retry, concurrent compiler preparation, two independent machines, repeated
stop, and GCC compilation and execution with all five packs unavailable.
Run the shell suite separately. Keep real-course testing and its inputs
private. This exercise does not establish distribution readiness.
