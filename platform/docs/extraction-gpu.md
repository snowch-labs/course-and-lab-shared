# Extraction report: GPU device (GPGPU-Sim) into `platform/devices/gpu`

> Historical report on the retired GPU build. For current work follow the
> [GPU simulation guidance](../README.md#gpu-simulation). The source references
> and licence review below apply only to the original experiment.

Date: 2026-12-13. Component: `platform/devices/gpu/`, version 0.1.0.
All build work ran in `/home/user/platform-build/gpu/` (downloads, checkouts,
toolchains, outputs, logs). Nothing built or downloaded is in the repository.

Sections 1–6 record what I ran and saw. Section 7 holds what I infer but did
not test. Section 8 covers licences, with quotations. Section 9 lists what is
unverified, open questions and risks. Section 10 covers the follow-up that
closed three reproducibility gaps: the emsdk pin, the manifest generator and
the host toolchain record. Sections 2–4 and 9 point to it where it changed
them.

**Summary.** Every artifact rebuilt from the extracted recipes is
byte-identical to cuda-python-lab's pin and to its vendored file. The
component's tests pass on both the vendored and the rebuilt artifact set
(30/30 each). The runtime matches cuda-python-lab's own build except for a
30-line deletion from `execution-trace.mjs`. The GPGPU-Sim patch series is
proven equivalent to `apply_driver_api.py`.

## 1. Which revision was extracted

| Repository | Revision | Role |
| --- | --- | --- |
| cuda-python-lab | `445a594c4a4dbb358fadfa6a56b90cc2dd6e8318` | `main` HEAD of the reference clone (merge of PR #232); the revision cuda-python-lab deploys |
| cuda-python-lab | `3ced65a29ad77df0ba77848019c8a0ee718bc3d7` | branch `cluster-device-identity`, **not merged into main**; direct child of `445a594`. **Extracted.** |
| gpu-infrastructure-lab | `ca206cb8d7ebd5d8d029de9f2140b8397dc90e16` | HEAD; `scripts/stage-simulator.mjs` pins cuda-python-lab `3ced65a` |

`3ced65a` is a superset of `445a594`. It adds per-device GPU UUIDs: the
`deviceUuids` worker field, `gpgpusim_set_device_uuid` in the driver patch,
and one test. These files differ between the two revisions:

- `scripts/build.mjs`: libcuda pin `acd2386…` vs `c47f5c2…`
- `src/numba-runtime.py`
- `src/run-worker.mjs`
- `tests/numba-docs.test.mjs`
- `tools/gpgpu-sim/README.md`
- `tools/gpgpu-sim/apply_driver_api.py`
- `vendor/libcuda.so.gz`

I chose `3ced65a` because gpu-infra-lab already runs it, and cuda-python-lab
main's calls are a subset of its protocol. Omitting `deviceUuids` keeps the
synthetic UUIDs. Both revisions are recorded in `manifest.json`
(`extractedFrom`, `artifacts["libcuda.so"].cudaPythonLabPin`).

Every file carries its source path, its sha256 and the source's sha256 in
`manifest.json` under `files`: `identicalToSource`, `identicalAtMainHead`, or
`how` for new files. Source repository: https://github.com/snowch/cuda-python-lab.

## 2. Old path to new path

Paths on the left are in cuda-python-lab at `3ced65a`; paths on the right are
relative to `platform/devices/gpu/`.

| Old path | New path | State |
| --- | --- | --- |
| `tools/gpgpu-sim/apply_driver_api.py` | `recipes/gpgpu-sim/apply_driver_api.py` | identical; kept as the reference |
| `tools/gpgpu-sim/build.sh` | `recipes/gpgpu-sim/build.sh` | line 33 runs `git -C gpgpu-sim apply "$HERE"/patches/*.patch` (plus a two-line comment) instead of `python3 "$HERE/apply_driver_api.py" gpgpu-sim`. Follow-up: pins zlib, emsdk, the installed toolchain and the CUDA headers, checked before compiling (section 10) |
| `tools/gpgpu-sim/README.md` | `recipes/gpgpu-sim/README.md` | adapted: usage line, the heading of the patch section, the licence path |
| (new) | `recipes/gpgpu-sim/patches/0001–0016-*.patch` | generated from `apply_driver_api.py` (section 5) |
| (new) | `recipes/gpgpu-sim/verify-patches.sh` | checks that the patches and the script give the same tree |
| `tools/nvptx/compile.cpp` | `recipes/nvptx/compile.cpp` | identical |
| `tools/nvptx/build.sh` | `recipes/nvptx/build.sh` | identical at extraction. Follow-up: pins the LLVM commit, emsdk and the installed toolchain, checked before compiling; emsdk is installed before the native tablegen build instead of after it (section 10) |
| `tools/nvptx/README.md` | `recipes/nvptx/README.md` | adapted usage line |
| `tools/libm/nv_math.cpp`, `shims.cpp`, `split.py` | `recipes/libm/` | identical |
| `tools/libm/build.sh` | `recipes/libm/build.sh` | identical at extraction. Follow-up: pins the LLVM and Emscripten (musl) commits, checked before compiling (section 10) |
| (new, follow-up) | `recipes/inputs.sh` | input checks the recipes source (section 10) |
| `tools/libm/README.md` | `recipes/libm/README.md` | adapted usage line |
| `vendor/README.md` | `recipes/python-packages/README.md` | adapted: Numba wheel recipe, NumPy and llvmlite-ir provenance |
| `src/run-worker.mjs`, `wasm-compiler.mjs`, `peer-transport.mjs`, `numba-runtime.py`, `cpu-runner.py`, `wasm-llvm-binding.py` | `src/` | identical |
| `src/execution-trace.mjs` | `src/execution-trace.mjs` | lines 125–154 removed (`traceState`, `chromeTrace`); deletion only, nothing else changed |
| runtime section of `scripts/build.mjs` (lines 47–96) | `scripts/assemble.mjs` | reimplemented; output checked byte-for-byte (section 4) |
| `vendor/libcuda.so.gz`, `gpgpusim.config`, `nvptx.{js,wasm}.gz`, `libm-nvptx.json.gz` | not committed | built by `scripts/build.sh`; sha256 in `manifest.json` `artifacts` |
| `vendor/numba-0.68.1-…whl`, `vendor/llvmlite-ir.zip` | not committed | sha256 and provenance in `manifest.json` `prebuiltInputs` |
| `vendor/gpgpu-sim-LICENSE.txt`, `libm-LICENSE.txt`, `pyodide-LICENSE.txt` | `licenses/` | identical |
| (new) | `licenses/emscripten-LICENSE.txt`, `licenses/NOTICES.md` | section 6 |
| `tests/numba-docs.test.mjs`, `tests/peer-transport.test.mjs`, `tests/numba-docs/*.py` (16) | `tests/` | identical |
| `tests/browser-support.mjs` | `tests/browser-support.mjs` | first 41 lines (`serveBuild`, `launchChromium`); the rest is course UI helpers |
| `tests/execution-timeline.test.mjs` (first test, lines 9–42) | `tests/execution-trace.test.mjs` | lines 23–32 (the `traceState`/`chromeTrace` assertions) omitted; three-line header |
| (new) | `tests/host/index.html` | blank page the browser tests open |
| (new) | `README.md`, `package.json`, `package-lock.json`, `manifest.json`, `scripts/build.sh`, `scripts/check.mjs`, `scripts/test.sh` | component interface, pins and commands |
| (new, follow-up) | `scripts/manifest.mjs`, `scripts/host-toolchain.mjs`, `tests/manifest.test.mjs` | manifest generator and drift check; host tool report (section 10) |

Not extracted: course UI and page modules, `src/release-contract.mjs`,
`dist/sw.js` (delivery layer, section 7.3), `src/calculation-experiments.mjs`
(course content), and `src/launch-observation.mjs` (see 7.1).

## 3. Commands

- `scripts/build.sh {gpgpu-sim|nvptx|libm|all} WORKDIR`: runs the recipe in
  `WORKDIR/<recipe>`, copies `out/*` to `WORKDIR/artifacts`, then runs
  `scripts/check.mjs`. check.mjs compares artifact sha256 and source
  checkouts (git HEADs, Emscripten version and release revision, CUDA include
  tree hash) with `manifest.json`.
- `node scripts/assemble.mjs ARTIFACTS INPUTS OUT`: writes the runtime and
  checks every input and output against `manifest.json` `runtime.files`
  (22 files).
- `scripts/test.sh WORKDIR [tests…]`: stages the component, runs `npm ci`,
  assembles, then runs `node --test --test-concurrency=1`.
- `recipes/gpgpu-sim/verify-patches.sh WORKDIR`: proves the patch series and
  the script give the same tree.
- `node scripts/manifest.mjs [--check | --audit-sources CLONE]`: regenerates or
  checks `manifest.json` (section 10).
- `node scripts/host-toolchain.mjs RECIPE`: prints the recipe's host tools
  and warns about versions that differ from the verified build;
  `scripts/build.sh` runs it.

## 4. Verification (ran)

### 4.1 Rebuilt artifacts against pins and vendored files

"Pin" is the sha256 in cuda-python-lab `scripts/build.mjs` at `3ced65a`.
"Vendored" is the raw file, or for `.gz` files the sha256 of `gzip -9n` of
the rebuilt output compared with the sha256 of the vendored `.gz`.

| Artifact | Recipe run | Expected sha256 (pin) | Rebuilt sha256 | Vendored comparison | Result |
| --- | --- | --- | --- | --- | --- |
| `libcuda.so` | component recipe, script variant (`work/gpgpu-sim`, 2 min 50 s) | `acd2386ff38a81c11536c0302efe7d5603f5097c3f6649d3e2b7535e343ba758` | `acd2386ff38a81c11536c0302efe7d5603f5097c3f6649d3e2b7535e343ba758` | gzip -9n `50191068194056956bd53cf838eca5072891cd3089f61bf733b070bc6c6c4ffc` = vendored `.gz` | match |
| `libcuda.so` | component `build.sh` with the patch series (`work/gpgpu-sim-patches`, 3 min 14 s) | `acd2386f…3ba758` | `acd2386ff38a81c11536c0302efe7d5603f5097c3f6649d3e2b7535e343ba758` | same as above | match |
| `libcuda.so` at main `445a594` | recipe from `445a594` (`work/gpgpu-sim-445a594`) | `c47f5c2423f4768e334f5efd888b0191d9cf3ffaf77253a93f605dbee7016e95` (main pin) | `c47f5c2423f4768e334f5efd888b0191d9cf3ffaf77253a93f605dbee7016e95` | gzip -9n `9a6c5403…` = main's vendored `.gz` | match |
| `gpgpusim.config` | gpgpu-sim | `22db9028ce5326ba07ddd7974c9aa996a358cdff395fecaa1ddee5f7f2307ebb` | `22db9028ce5326ba07ddd7974c9aa996a358cdff395fecaa1ddee5f7f2307ebb` | identical to vendored | match |
| `libm-nvptx.json` | component recipe (`work/libm`, 20 s) | `b929a7fac2fe6795b8261f8fcb38b40f5587187640188b4f765870bf4f68c7bc` | `b929a7fac2fe6795b8261f8fcb38b40f5587187640188b4f765870bf4f68c7bc` | gzip -9n `28978aecef290b0e4249c5f310d35bc90b724fe77a86549a3d5e58da2d896095` = vendored `.gz` | match |
| `libm-LICENSE.txt` | libm | not pinned in build.mjs (copied) | `91106aed10b28412002e9f26d6da17bf567a9495a3d39a2c9892d66b089d17b8` | identical to vendored | match |
| `nvptx.js` | component recipe (`work/nvptx`, 27 min with 4 jobs) | `3219ccde0085f68b71c6710cddf506a050998722b80e34354aae63aed799122e` | `3219ccde0085f68b71c6710cddf506a050998722b80e34354aae63aed799122e` | gzip -9n `ac1f1c5e3754639400498e38aa0d653faa3535d303a4f8d1192b13aefb508296` = vendored `.gz` | match |
| `nvptx.wasm` | component recipe (`work/nvptx`, same run) | `d242f3fb23b08d3366a1fd6e88ccc0f77c7144a9a5192a2c2ac00e7aca39943d` | `d242f3fb23b08d3366a1fd6e88ccc0f77c7144a9a5192a2c2ac00e7aca39943d` | gzip -9n `0cb7996c1c42dfb1e15226a76e78aae2ac4189b90841915d301d0bc5e00cf747` = vendored `.gz` | match |

Resolved build inputs, all recorded in `manifest.json` `recipes`:

- GPGPU-Sim `c3eeb6d19016960ab66789efdd8a3200cc30222a`
- zlib v1.3.1 `51b7f2abdade71cd9bb0e7a373ef2610ec6f9daf`
- Emscripten 3.1.58 (emscripten-releases `a4d4afb626c5010f6ccda4638b8d77579a63782e`) and 4.0.20 (`c387d7a7e9537d0041d2c3ae71b7538cc978104e`)
- emsdk `5ae2b4675db7bf3f066f9b2c74f6e45837e2c0dd`, tag 7.0.5. The extracted recipe cloned the default branch; it is pinned since the follow-up (section 10).
- llvm-project `llvmorg-23.1.0` = `ea7d852a70e8bdfaf601d6626a760f9771b2c4b4`
- Emscripten 4.0.20's emscripten commit for libm is `6913738ec5371a88c4af5a80db0ab42bad3de681`; musl 1.2.5
- CUDA header wheels: three wheels with sha256s, and the include tree hash `8548bb97…`

All six rebuilt artifacts match. No build was non-reproducible, so no
functional-equivalence argument was needed. `node scripts/check.mjs
<recipe> WORKDIR` passed for all three recipes on the rebuilt outputs (libcuda
from the patch-series build). It also confirmed the GPGPU-Sim, zlib and LLVM
commits, the Emscripten versions and release revisions, the musl source commit
and the CUDA include tree hash. The assembled runtime from the rebuilt set
(`work/test-rebuilt/stage/dist/runtime`) is identical (`diff -r`) to
cuda-python-lab's `dist/runtime` at `3ced65a`.

Unpinned inputs observed: Ubuntu 24.04.5 host packages (bison 3.8.2, flex
2.6.4, which I installed for the build, cmake 3.28.3, gcc 13.3.0, clang-18
18.1.3), python3 3.13.18 and node 22.23.5. They are listed under
`manifest.json` `hostToolchain` with `pinned: false`. Section 10 records the
exact versions and what is known about host independence.

### 4.2 Prebuilt inputs (not rebuilt)

| Input | sha256 | Check |
| --- | --- | --- |
| `numba-0.68.1-cp312-cp312-pyodide_2024_0_wasm32.whl` | `918de23b33f1afffefe3ac47fd01eb91579709e6bec92c343a3f182710ecd893` | equals the pin in build.mjs; **not rebuilt** (recipe text in `recipes/python-packages/README.md`) |
| `numpy-2.0.2-cp312-cp312-pyodide_2024_0_wasm32.whl` | `ebb61241d962b98b21597d7ce43b67668a6d5bab3acec4fbe958657320d7cd08` | equals the `numpy` entry of `pyodide-lock.json` in npm `pyodide@0.27.7`; assemble.mjs checks this |
| `llvmlite-ir.zip` | `7c1ba9d86b05da3e6c9961662acb1ec8453901fea5f0168c6a2e6c157aa3a402` | equals the pin; its 14 members are byte-identical to the same paths in the PyPI sdist `llvmlite-0.50.0.tar.gz` (sha256 `f2a2cd6ec9ffcc1b7147dea0d7a49efebf17a2b434e0c2844fe175999d571eb4`). The zip container was not reproduced. |

### 4.3 Runtime files compared with their sources

- `scripts/assemble.mjs`, given the vendored artifact set, printed
  "Assembled 22 files … all match manifest.json".
- `stage/dist/runtime/` is **byte-identical** (every file) to cuda-python-lab
  `dist/runtime/` built by cuda-python-lab's own `npm run build` at
  `3ced65a`. That covers `llvmlite.zip` `d78fe17c…`, the patched
  `pyodide.mjs` `ff89fd27…` and `nvptx.mjs` `c8ca9ce0…`. The two cuda-python-lab
  builds (`3ced65a` and `445a594`) differ in `runtime/` only in `libcuda.so`.
- Top-level runtime modules compared with cuda-python-lab `dist/` at
  `3ced65a`: `run-worker.mjs`, `wasm-compiler.mjs`, `peer-transport.mjs`,
  `numba-runtime.py` and `cpu-runner.py` are identical. `wasm-llvm-binding.py`
  is identical to its source (it ships inside `llvmlite.zip`).
  **One difference:** `execution-trace.mjs` lacks lines 125–154 of the
  course file. The deleted block is exactly:
  - `export function traceState(state, source, caseId)`: course UI state
    (stale, unavailable or ready for a lesson case);
  - `export async function chromeTrace(trace, source)`: exports a Chrome
    trace file whose metadata hard-codes `'CUDA Python Lab'`.

  Neither is imported by any runtime file or by gpu-infra-lab.
- Recipes: `build.sh`/`compile.cpp` (nvptx), all libm sources and
  `apply_driver_api.py` were identical at extraction, and
  `recipes/gpgpu-sim/build.sh` differed only at line 33. The READMEs are
  adapted, as listed in section 2. The follow-up changed the three
  `build.sh` files (section 10); `manifest.json` `files` records the
  current state of every file.

### 4.4 Device facts in the component README

I ran a probe program in the assembled runtime (Chrome, vendored set) and
corrected the README from its output:

- name `GPGPU-Sim`; compute capability (8, 0); 108 multiprocessors; warp 32;
  max 1,024 threads per block;
- `cuMemGetInfo` (67108864, 67108864);
- default device 0 UUID `GPU-47504750-5500-4000-8000-000000000001`;
- `cuDriverGetVersion` (12, 8) when `driverVersion` is omitted, and (12, 2)
  with `12020`. This default was missing from the README and is now stated;
- launches of (1, 1025) and (1025, 1024) are rejected with "Launch up to 1,024
  threads per block and 1,048,576 threads per browser launch.", while
  (1024, 1024) runs;
- `cuda.event_elapsed_time` = 0.0;
- `"multi-cuda"` with no copies reports transport profile `nvlink` and empty
  links;
- `"python"` mode runs CPython 3.12.7.

The occupancy constants (2,048 threads per SM, 1,024 per block, 108 SMs) are
read from `apply_driver_api.py` lines 721–743; I did not probe the queries.

## 5. Patch series verdict

**The patch series is proven byte-identical in effect to `apply_driver_api.py`,
and the component's `build.sh` now uses it. The script is kept beside it as the
reference.**

How the series was made: `tools/make_patch_series.py` (outside the repo) ran
truncated prefixes of `apply_driver_api.py` on fresh pristine trees. It
committed each step and ran `git format-patch --zero-commit`, with a fixed
author (the cuda-python-lab author from `git log`) and date
`2026-12-13T15:35:51Z`. That gives 16 patches touching 20 files, all LF.

Evidence:

1. The tree after `git apply` of 0001–0016, the tree after GNU `patch -p1`,
   and the tree after `apply_driver_api.py` on pristine `c3eeb6d` are
   identical in file set, content and file mode. An early mode mismatch came
   from my `git archive` extraction, not the patches; copying with `cp -a`
   removed it.
2. `recipes/gpgpu-sim/verify-patches.sh` passes. Negative control: I
   tampered with 0007 (`*major = 9`) and it failed with exit 1.
3. `build.sh` using the patches produced `libcuda.so` `acd2386…`, identical to
   the script build and the pin.

Limitation: patch 0007 references `lab_device_uuid`, which only 0016
defines, so commits before 0016 do not build alone. The commit message
says this. The series is equivalent as a whole, not commit by commit.

Upstreamability. This is my reading of the diffs; I have not discussed it
with GPGPU-Sim maintainers.

- Likely upstreamable bug fixes:
  - 0003: PTX loaded from a string parsed once.
  - 0008: LLVM NVPTX output (`.common`, double literals, `%Lx`), `copysign`.
  - 0012: device printf conversions.
  - 0013: `neg` of +0, `setp.eq/ne.b16/b32`.
  - 0014: `arg_buffer_t` copy.
  - 0010: PDOM message spam.
- Likely upstreamable features:
  - 0001 and 0007: driver API completions, minus the lab parts noted below.
  - 0009 and 0011: cooperative launch.
  - `cvta.const` and `%dynamic_smem_size`.
  - 0005 and 0006: wasm32 and musl portability guards.
  - 0002 and 0004: the no-threads mode, perhaps as an opt-in option.
- Lab-specific:
  - 0016: the 64 MiB allocator budget, two devices, visibility and UUIDs.
  - Compute capability 8.0 hard-coding in the driver.
  - 0015: occupancy constants.
  - Returning errors for unsupported calls instead of upstream's abort.

## 6. Test results (ran)

Browser: Chrome for Testing 158.0.8127.88 at `/usr/bin/google-chrome`,
passed as `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH`. Playwright's own Chromium
download was blocked (403), and playwright-core 1.65.1 expects 159.0.8154.6.

| Run | Artifact set | Tests | Pass | Fail | Duration |
| --- | --- | --- | --- | --- | --- |
| Baseline: cuda-python-lab `3ced65a`, `node --test tests/numba-docs.test.mjs tests/peer-transport.test.mjs` in its own checkout | course dist | 29 | 29 | 0 | 165 s |
| Component `scripts/test.sh` (all 4 test files) | vendored set | 30 | 30 | 0 | 134 s |
| Component `scripts/test.sh` (all 4 test files) | rebuilt set | 30 | 30 | 0 | 106 s |

How the 30 are counted:

- 1 execution-trace unit test;
- the doc test: 1 test with 24 subtests ("Numba's CUDA documentation
  examples run on GPGPU-Sim");
- device inventory, memory and visibility;
- the UUID test ("a cluster worker keeps assigned UUIDs…");
- 2 peer-transport tests.

The baseline count is the same minus the execution-trace test, which in the
course lives in `execution-timeline.test.mjs`.

Logs are in `/home/user/platform-build/gpu/logs/`: `test-vendored.log`,
`test-rebuilt.log`, `nvptx.log` and `probe.log`.

Not run: the slow documentation examples (`NUMBA_DOCS_ALL=1`), in either
place. Main's (`445a594`) `numba-docs.test.mjs` was not run separately. It is
the `3ced65a` file without the UUID test and without passing `deviceUuids`
(I checked with `diff`), so it adds no coverage.

## 7. Seams and migration notes (inferred; not done)

### 7.1 cuda-python-lab changes needed to consume the component

1. **execution-trace.mjs.** `traceState` and `chromeTrace` move into a
   course module. Their importers are:
   - `src/compiler-lab.mjs`
   - `src/execution-timeline.mjs`
   - `src/memory-execution-review.mjs`
   - `src/memory-investigations.mjs`
   - `tests/execution-timeline.test.mjs`

   The course module can re-export the component's functions. Lines 23–32 of
   the test move with them.
2. **scripts/build.mjs.** Replace the vendored-artifact block (lines 47–96)
   with fetching the component's released artifacts, checked against
   `manifest.json`. Alternatively, run `scripts/assemble.mjs` into
   `dist/runtime/`. Copy the top-level `run-worker.mjs`, `wasm-compiler.mjs`,
   `peer-transport.mjs`, `execution-trace.mjs`, `numba-runtime.py` and
   `cpu-runner.py` from the component. `tools/gpgpu-sim`, `tools/nvptx`,
   `tools/libm` and the artifact files in `vendor/` can then go.
3. **Course-flavoured text kept verbatim in shared code** (no behaviour
   change was allowed, so these remain):
   - `src/wasm-compiler.mjs` line 21, "Run it in the GPU notebook.";
   - `src/numba-runtime.py` lines 774–775, which alias `numba_cuda_mlir` to
     Numba for the course's migration doc.

   Making them configurable would be a behaviour/API change for the user to
   decide.
4. **Tests.**
   - `tests/browser-support.mjs`: the course keeps its own, now a superset
     of the component's first 41 lines.
   - `numba-docs.test.mjs` and `peer-transport.test.mjs` can be deleted from
     the course once it consumes the component.
5. **Page-side modules not in the runtime import closure**:
   - `src/browser-runner.mjs`: DOM-bound lesson runner; stays in the course.
   - `src/launch-observation.mjs`: `bindLaunchReport` and
     `validateLaunchReport` are a general check of the worker's
     `launchReport`, like `bindPeerReport`, but sit beside
     `observationState` (course UI). Candidate to move later under the same
     split as execution-trace.
6. **Main vs branch.** cuda-python-lab main does not yet have `3ced65a`.
   Adopting the component brings in the UUID feature (it is inert when
   `deviceUuids` is omitted) and changes the pinned `libcuda.so` from
   `c47f5c2…` to `acd2386…`.

### 7.2 gpu-infrastructure-lab: `scripts/stage-simulator.mjs`

Today it clones cuda-python-lab at `3ced65a` into
`node_modules/.cache/cuda-python-lab/<rev>/`, runs `npm ci` and
`npm run build`, then copies:

- `dist/runtime/`;
- `run-worker.mjs`, `execution-trace.mjs`, `peer-transport.mjs`,
  `wasm-compiler.mjs` and `numba-runtime.py` into `assets/simulator/`.

It does not copy `cpu-runner.py`. gpu-infra-lab has its own Python worker.
`run-worker.mjs` line 23 fetches `./cpu-runner.py` for `"python"` mode, so
that mode is not usable from gpu-infra-lab's staged copy. I inferred this
from the code and did not run it.

It also takes three things that are not part of this component:

- `dist/sw.js` and `src/release-contract.mjs` (`validateRelease`): the
  offline delivery layer;
- `src/calculation-experiments.mjs`: course content, the sources of
  exercises `18-peer.py` and `18-collective.py`.

Proposed migration:

1. Fetch a versioned component release (section 7.4) and check every file
   against the release's `manifest.json` sha256s, instead of cloning and
   building the course.
2. Copy the same five modules plus `runtime/` from the release.
   `execution-trace.mjs` loses only `traceState`/`chromeTrace`, which
   gpu-infra-lab does not use (grep found no reference).
3. Until they have a home, keep taking `sw.js`/`release-contract.mjs` and
   `calculation-experiments.mjs` from the course at a pinned revision.
4. `src/cluster/workload.mjs` already sends `deviceUuids`, `driverVersion`
   and `visibleDevices: [0]`, which the component supports unchanged.

### 7.3 Delivery layer

`release-contract.mjs` and `sw.js` are imported by no runtime file. They
package and cache a whole site, so I left them out. Whether they become a
platform delivery module is an open question.

### 7.4 Publishing and pinning (proposal)

- Release tag per component version, e.g. `devices-gpu-v0.1.0`.
- Assets:
  - the six artifacts, raw and `gzip -9n` (the `.gz` hashes are already in
    `manifest.json`);
  - the two prebuilt Python inputs;
  - `manifest.json` itself;
  - optionally an assembled `runtime.tar` made with a fixed mtime and
    owner, and sorted.
- Consumers pin: the tag, the sha256 of `manifest.json`, and per-file sha256s
  from it. They verify after download and refuse a mismatch, which is what
  build.mjs `checkedAsset` already does.
- Publishing is CI-only: build from the recipes, run `scripts/check.mjs`
  (fails unless the rebuilt hashes match), run `scripts/test.sh`, then
  upload.

### 7.5 gpu-infra-lab shims that could later become an NVML-compatible surface here

| File | What it is |
| --- | --- |
| `src/cluster/pynvml.py` (135 lines) | "Course implementation of the supported nvidia-ml-py calls". Reads `/gpu-cluster-nvml.json`. Covers `nvmlInit`/`Shutdown`, `SystemGetDriverVersion`, `DeviceGetCount`, handles by index and UUID, `Name`, `UUID`, `PciInfo`, `MemoryInfo`, `UtilizationRates`, `Temperature`, `PowerUsage`, `ComputeRunningProcesses`, `TopologyCommonAncestor`, `MigMode`, and a `__getattr__` fallback |
| `src/python-worker.mjs` (30 lines) | Fetches `pynvml.py` and writes it plus the inventory JSON into Pyodide's file system |
| `src/cluster/workload.mjs` (52 lines) | Runs a Numba allocation workload through `assets/simulator/run-worker.mjs`, with UUID and driver version |
| `src/cluster/tools.mjs` (273 lines) | Templated `nvidia-smi` and related command output |
| `src/cluster/telemetry.mjs` (184 lines) | Modelled utilisation, temperature and power values behind the NVML answers |
| `linux-guest/guest.mjs` | `simulate()` through `assets/simulator/run-worker.mjs` |

Values in pynvml, tools and telemetry are **model values** (cluster
model), not simulator results. A platform NVML surface should keep that
labelling.

### 7.6 Where the 64 MiB limit is enforced

- `libcuda.so`: `LAB_MEMORY_SIZE` in `apply_driver_api.py` lines 758, 937,
  944, 946, 1011 and 1051–1052 (patch 0016). This is the per-device
  allocator budget that `cuMemGetInfo` reports and the probe confirmed.
- `src/execution-trace.mjs` `validateEvent`: rejects trace events whose
  `bytes` exceed 64 MiB (line 37).
- Tests: `tests/numba-docs.test.mjs`, the device inventory test.
- gpu-infra-lab enforces separate, smaller or modelled limits, not the
  simulator's:
  - `src/cluster/ui.mjs` lines 139–144 cap a workload at 1–48 MiB, checked
    against `gpu.memoryMiB`;
  - `src/cluster/model.mjs` line 35 models 40,960 or 24,576 MiB GPUs.

## 8. Licences (quoted sources in `licenses/NOTICES.md`)

- Shipped:
  - `gpgpu-sim-LICENSE.txt`: hand-assembled bundle from the course.
  - `libm-LICENSE.txt`: generated by the libm recipe and verified
    identical.
  - `pyodide-LICENSE.txt`: MPL 2.0.
- Sections of the bundle located by comparison with upstream files:
  - Emscripten: lines 1–59 only;
  - LLVM `llvm/LICENSE.TXT`: lines 105–384, exact;
  - GPGPU-Sim `COPYRIGHT`: lines 1085–1160, ignoring trailing whitespace;
  - zlib v1.3.1: lines 1266–1288, exact, and a copy at 1293–1315;
  - NVIDIA notice: lines 1317–1355.
- Untraced sections: MIT "Copyright (c) 2026 Anutosh Bhat", BSD Google 2010,
  NumPy, OpenBLAS, PSF, and the rest of a second Emscripten section.
- `nvptx.wasm` has no licence file of its own. Its LLVM licence is inside the
  bundle, which carries the old heading "gpgpu-sim.wasm".
- Built from, not redistributed: the NVIDIA CUDA 12.8 headers from three
  PyPI wheels (checksums in the manifest). Wheel metadata says
  `License: NVIDIA Proprietary Software`. From
  `nvidia_cuda_runtime_cu12-12.8.90.dist-info/License.txt` (sha256
  `ad6f5853fba0ca0d159d0f58d49ae49830c2f8c93f7a92648b9ce90adb4c6ccd`):
  - 1.1.1 License Grant: "Install and use the SDK", "Modify and create
    derivative works of sample source code delivered in the SDK", and
    "Distribute those portions of the SDK that are identified in this
    Agreement as distributable, as incorporated in object code format into a
    software application that meets the distribution requirements".
  - 1.2 Limitations, item 2: "Except as expressly provided in this
    Agreement, you may not copy, sell, rent, sublicense, transfer,
    distribute, modify, or create derivative works of any portion of the
    SDK."
  - Item 5: "You may not use the SDK in any manner that would cause it to
    become subject to an open source software license."

  The recipe's existing comment says the CUDA headers contribute
  declarations and types only (`cuda-math.h` include dropped; "the object is
  byte-identical without it"). I did not independently test that claim. Whether
  compiling the BSD-licensed GPGPU-Sim against these headers and publishing
  the binary is within the EULA is a legal question I cannot answer.
- `licenses/emscripten-LICENSE.txt` (Emscripten 4.0.20 `LICENSE`, identical
  in 3.1.58) is included for reference and not shipped.

## 9. Unverified items, open questions, risks

Unverified:

- The Numba Pyodide wheel was not rebuilt. Its recipe text was moved, not
  run.
- The `llvmlite-ir.zip` container was not reproduced, only its members.
- The six untraced licence bundle sections.
- The slow documentation examples (`NUMBA_DOCS_ALL=1`).
- Results on Playwright's pinned Chromium 159; only Chrome 158 was used.
- Reproducibility on a host other than Ubuntu 24.04.5 x86_64. Section 10
  says which host tools were varied and which were not.
- The upstreamability notes in section 5.

Open questions for the user:

1. The extracted revision `3ced65a` is an unmerged cuda-python-lab branch.
   Merge it first, or accept that the component is ahead of course main?
2. Adopt the patch series as the build input permanently and retire
   `apply_driver_api.py`, or keep the script? Both are present now; the
   build uses the patches.
3. Where should `release-contract.mjs`/`sw.js` live: a platform delivery
   module, or stay in the course?
4. Should `traceState`/`chromeTrace` and `launch-observation.mjs` get a
   general page-side home in this component? Doing so would mean giving
   `chromeTrace` a configurable product name.
5. Should the course-flavoured texts (7.1 item 3) become configuration
   (an interface change)?
6. CUDA EULA: is publishing a binary built against the NVIDIA headers
   acceptable? This needs a legal answer.
7. The licence bundle: retitle "gpgpu-sim.wasm", give `nvptx.wasm` its own
   notice file, and trace the remaining sections?

Risks:

- **emsdk was unpinned** at extraction. Resolved by the follow-up: emsdk,
  the installed toolchain and every tag are pinned and checked before
  compiling (section 10).
- **Host toolchains are unpinned.** Their versions are now recorded and
  reported on every build (section 10). Independence is shown for some tools
  and not established for others, notably flex and bison (libcuda.so) and
  the LLVM 18 toolchain (libm).
- **Generated files** were produced by a generator outside the repo at
  extraction. Resolved by the follow-up: `scripts/manifest.mjs`, with drift
  detected by a test (section 10).
- **Browser version.** The browser used is one major version behind
  playwright-core's pin.

## 10. Follow-up: reproducibility gaps (ran)

This follow-up changed no artifact. All six were rebuilt with the new
recipes and are byte-identical to the pins (10.1).

### 10.1 emsdk and every fetched input pinned before compiling

What changed:

- Each recipe now names its pins:
  - `EMSDK_COMMIT=5ae2b4675db7bf3f066f9b2c74f6e45837e2c0dd`: emsdk tag
    7.0.5, the commit the extraction builds had cloned;
  - `EMSCRIPTEN_TREE`;
  - `ZLIB_COMMIT`;
  - `LLVM_COMMIT` (nvptx, libm);
  - `EMSCRIPTEN_COMMIT` (libm's musl source);
  - `CUDA_INCLUDE_TREE`.

  The Emscripten versions (3.1.58, 4.0.20) are unchanged.
- The recipes source a new file, `recipes/inputs.sh`:
  - `expect_head` stops unless a checkout is at the pinned commit.
  - `tree_sha256` and `expect_tree` hash a directory's files and symlinks.
  - `emsdk_install` fetches emsdk by commit and checks HEAD. It then runs
    `emsdk install` and `activate`, and checks the installed toolchain's
    content: `upstream/` and `node/`, which hold Emscripten, its clang and
    LLVM, binaryen and Node.js 24.19.0. Emscripten's `cache/` and
    `__pycache__` are excluded because the build writes them.

  The emsdk commit fixes emsdk's scripts and its version-to-release table.
  The tree hash fixes the binaries emsdk downloads, which emsdk does not
  verify.
- Every check runs before anything compiles. In the nvptx recipe this moved
  `emsdk install`/`activate` before the native tablegen build. Its
  environment is still sourced only after that build, as before.
- `scripts/check.mjs` repeats the checks after a build: the emsdk commit
  and toolchain tree are new, alongside the existing commit, version and
  CUDA-tree checks.
- `manifest.json` records:
  - `recipes.*.inputs.emsdk` (commit and tag);
  - `emscripten.installTreeSha256`, with its method and platform;
  - `checkedBeforeCompiling` on each input.

Evidence (ran):

1. **The toolchain tree hash is stable across independent installs.**
   - Emscripten 3.1.58: six installs gave
     `7d84867705d7ad67f741009af0e2f56dec750774dc85bc550990773168f571ea`:
     `work/gpgpu-sim`, `gpgpu-sim-patches`, `gpgpu-sim-445a594`, `pinned`,
     `variant` (whose emsdk ran under Python 3.12) and
     `gpgpu-sim-postupgrade`.
   - Emscripten 4.0.20: three installs gave
     `f5012c02c20a96779e1fd8aaeaddbf91721632dafa9955400972ceb60e6aa8a0`:
     `work/nvptx`, `pinned` and `variant`.
2. **Negative controls.** These ran on scratch copies of the recipes and work
   directories (logs `logs/negative-*.log`). Each stopped with a non-zero
   exit and created no build directory:
   - an emsdk pin naming a nonexistent commit: `git fetch` refused it;
   - a wrong `ZLIB_COMMIT`: "zlib-src is at 51b7f2ab…, expected the pinned
     00000000…";
   - one byte appended to `cuda/include/cuda.h`: the include tree hash
     differed;
   - one line appended to the installed `emcc.py`: the toolchain tree hash
     differed.
3. **Pinned rebuild.** `scripts/build.sh all work/pinned` ran from an empty
   work directory with the reference host tools and `JOBS=2`, in 63 min
   while sharing the host with other agents. All checks passed. A final
   `check.mjs` run with the finished component passed: 10, 8 and 5 checks
   for gpgpu-sim, nvptx and libm.

| Artifact | Pin (manifest.json) | Pinned rebuild | Host-variant rebuild (10.3) |
| --- | --- | --- | --- |
| `libcuda.so` | `acd2386ff38a81c11536c0302efe7d5603f5097c3f6649d3e2b7535e343ba758` | identical | identical |
| `gpgpusim.config` | `22db9028ce5326ba07ddd7974c9aa996a358cdff395fecaa1ddee5f7f2307ebb` | identical | identical |
| `nvptx.js` | `3219ccde0085f68b71c6710cddf506a050998722b80e34354aae63aed799122e` | identical | identical |
| `nvptx.wasm` | `d242f3fb23b08d3366a1fd6e88ccc0f77c7144a9a5192a2c2ac00e7aca39943d` | identical | identical |
| `libm-nvptx.json` | `b929a7fac2fe6795b8261f8fcb38b40f5587187640188b4f765870bf4f68c7bc` | identical | identical |
| `libm-LICENSE.txt` | `91106aed10b28412002e9f26d6da17bf567a9495a3d39a2c9892d66b089d17b8` | identical | identical |

`scripts/test.sh work/pinned` (all five test files, Chrome 158): 31 tests,
31 pass, 0 fail. That is the 30 of section 6 plus the new manifest test.

Scope: the toolchain tree pins are for emsdk's Linux x86_64 binaries. On
another host platform emsdk installs other binaries, so the build stops
there until that platform's pin is verified. The error message says so.

### 10.2 Manifest generator in the component

- **Where.** `scripts/manifest.mjs` (Node, no dependencies). It replaces
  `/home/user/platform-build/gpu/tools/make_manifest.py`, which needed
  checkouts of two cuda-python-lab revisions and a built course `dist/`.
- **Design.** `manifest.json` is both input and output:
  - Hand-recorded facts (pins, checksums, host tools, each file's source,
    `sourceSha256` and `how`) are edited in place.
  - The generator recomputes what derives from the component's files:
    every file's sha256 and `identicalToSource`, and `runtime.files` for
    the six source modules.
  - It now lists every component file except `manifest.json`. Before, it
    listed a subset that omitted the README, package files and scripts.
- **It refuses contradictions:**
  - a file without a record, or a record without a file;
  - a recipe pin that differs from `recipes.*.inputs`;
  - a `runtime/` checksum that differs from the artifact, wheel or licence
    it copies.
- **Commands:**
  - `node scripts/manifest.mjs`: regenerate;
  - `--check`: exit 1 unless current;
  - `--audit-sources CLONE`: re-derives the source records with `git show`
    at `extractedFrom.commit` and `extractedFrom.main`.
- **Drift is detected** by three things:
  - `tests/manifest.test.mjs`, which `scripts/test.sh` runs;
  - the first check in `scripts/check.mjs`;
  - `scripts/build.sh`, which starts with `--check`.

Evidence (ran):

- Node's JSON output reproduced the Python-written manifest byte for byte
  before the switch.
- The first generation changed only the expected entries: sha256 of the
  three edited `build.sh` files, `identicalToSource` false for nvptx/libm
  `build.sh`, and records for the new and previously unlisted files.
- `--audit-sources` against the `3ced65a` clone: all 42 source records
  match. Against the reference clone, which lacks the unmerged `3ced65a`, it
  refuses with "does not contain 3ced65a…; fetch it first".
- Negative controls on a scratch copy each gave exit 1 with a specific
  message: a changed `EMSDK_COMMIT` in a recipe, a one-line edit to
  `src/run-worker.mjs`, an unrecorded new file, and a tampered
  `artifacts["libcuda.so"].sha256`. The restored copy passes.
- The manifest test passes in place and in `scripts/test.sh`'s staged copy.

### 10.3 Host toolchain

- **Recorded:** `manifest.json` `hostToolchain.tools` holds the command, exact
  version line, Ubuntu package and recipes for each tool used:

  | Tool | Version | Package |
  | --- | --- | --- |
  | git | git version 2.43.0 | git 1:2.43.0-1ubuntu7.4 |
  | python3 | Python 3.13.18 | `/usr/local/bin/python3`, not a distribution package |
  | cmake | 3.28.3 | cmake 3.28.3-1build7 |
  | make | GNU Make 4.3 | make 4.3-4.1build2 |
  | ninja | 1.11.1 | ninja-build 1.11.1-2 |
  | flex | 2.6.4 | flex 2.6.4-8.2build1 |
  | bison | GNU Bison 3.8.2 | bison 2:3.8.2+dfsg-1ubuntu0.24.04.1 |
  | cc, c++ | gcc 13.3.0 | gcc-13/g++-13 13.3.0-6ubuntu2~24.04.1 |
  | clang | Ubuntu clang 18.1.3 | clang-18 1:18.1.3-1ubuntu1 |
  | LLVM tools | LLVM 18.1.3 | llvm-18 1:18.1.3-1ubuntu1 |
  | node | v22.23.5 | `/opt/node22`, not a distribution package |

  Verified on Ubuntu 24.04.5 x86_64.
- **Printed and checked:** `scripts/host-toolchain.mjs RECIPE`, run by
  `scripts/build.sh` before each recipe, prints each tool's path and
  version. It honours the recipes' `CC`, `CXX`, `CLANG` and `LLVM_BIN`. It
  warns, and does not fail, when a version differs (seen working in
  `logs/variant-*.log`).
- **Independence experiments.** "Shown" means every output was
  byte-identical with the tool changed.

  | Recipe | Changed | Result |
  | --- | --- | --- |
  | libm | python3 3.12.3 (PATH shim) | shown, identical |
  | gpgpu-sim | python3 3.12.3 and cmake 3.31.6 (PyPI); the CMake cache and emcc's `cpython-312` bytecode confirm both were used | shown, identical |
  | nvptx | python3 3.12.3, cmake 3.31.6, ninja 1.13.0 (PyPI), and clang-18 instead of gcc-13 as the host compiler for `llvm-tblgen` (confirmed in its CMake cache) | shown, identical (56 min, `JOBS=2`) |
  | libm | clang-19 and LLVM-19 tools (apt) | recipe fails: LLVM 19's `opt` reports "unknown function pass 'lowerswitch'" |
  | libm | clang-19 with LLVM-18 tools | recipe fails: LLVM 18's `llvm-link` cannot read clang-19 bitcode ("Invalid attribute group entry") |
  | all | libc6 2.39-0ubuntu8.12 to .13; libstdc++6 and libgcc-s1 14.2.0-4ubuntu2~24.04.1 to ~24.04.2 | shown, identical (see 10.5) |

- **Not established:**
  - flex and bison: they generate the PTX parsers compiled into
    `libcuda.so`, and only one version was available;
  - make;
  - other LLVM 18 builds for libm;
  - Node versions other than 22.23.5 for assembly;
  - other operating systems and architectures.

  The libm recipe's comment "any clang with the NVPTX target" is not
  accurate for LLVM 19. I left the recipe text unchanged; this is for the
  owner.

The README's new "Host toolchain and reproducibility" section states the
same per output.

### 10.4 Documentation fixes

- **"gpgpu-sim.wasm".** None of the component's READMEs uses the old name.
  It appears only in `licenses/NOTICES.md`, which quotes the bundle's
  heading and calls it an earlier name. That is accurate, so it is
  unchanged. The bundled licence file is untouched.
- **README "What the results are"** was rewritten against the course design
  guide ("Execution backend portability"; "Use real software for the
  concept being taught"):
  - It separates real software, lab implementations of closed NVIDIA
    components (`libcuda.so`, PTX from LLVM instead of NVVM, libm instead
    of libdevice, device identity as configuration), functional results,
    model estimates, what is not modelled, and physical measurements.
  - Corrections: `cuEventElapsedTime` (always 0) moved from model estimates
    to not modelled. Occupancy answers are now described exactly: block
    size and fixed A100 limits only, registers and shared memory ignored,
    read from the patch.
  - It now says the libm functions were not compared with libdevice.
- **README build section.** "the unchanged recipe" was inaccurate and is
  corrected. The nvptx time is now about 30 min on 4 cores. New sections
  cover `manifest.json` and the host toolchain.

### 10.5 Side effect on the shared host (ran; disclosed)

To try clang-19 I ran `apt-get install -y clang-19 llvm-19` at 17:03:12.
Besides installing 18 packages, apt **upgraded 22 shared system packages**:

- libc6, libc6-dev, libc-bin and locales: 2.39-0ubuntu8.12 to .13;
- libstdc++6, libgcc-s1, libgomp1, the sanitizer runtimes and gcc-14-base:
  14.2.0-4ubuntu2~24.04.1 to ~24.04.2;
- libicu74.

Both gpgpu-sim builds had started within about a minute of it, and both
nvptx builds ran entirely after it. To be certain, I rebuilt libm and
gpgpu-sim again from empty work directories after the upgrade
(`logs/libm-postupgrade.log`, `logs/gpgpu-sim-postupgrade.log`). Both
matched, so all six outputs are shown identical on the upgraded
libraries.

I then removed the 18 newly installed packages (`apt-get remove`; clang-18
and gcc-13 are unchanged). I did not downgrade the upgraded libraries:
reverting libc on a live shared host is riskier than keeping an Ubuntu
update. Another agent installed packages on this host during the same
period (apt history shows acpica-tools at 17:38).
