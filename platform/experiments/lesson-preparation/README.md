# Verify per-machine preparation with a C library lesson

This is a private integration test for [the shared shell](../../shell/README.md#prepare-fixed-lesson-dependencies-on-a-machine).
It requires an existing owner-authorised LZ4 Fast pilot. It cannot fetch
or export a guest or a course. The shared shell itself needs none of the
test files. No lab repository or release is changed.

## Reproduce

Use Node 22+, Playwright with Chromium and the private pilot directory
containing the reviewed `runtime/` and `ui7/` trees. Keep them outside Git.
From this directory in a private Linux workspace run the following.

```sh
export PILOT=/absolute/path/to/private-pilot
export CHROMIUM=/usr/bin/chromium
bash -n prep.sh
node cases.cjs
node fast.cjs
```

The two commands start separate headless Chromium sessions. Each test
binds an ephemeral loopback port, checks the two receipt pins, hashes every
listed file and checks served bytes again. The fixture appends an automation
bridge to the verified page module in memory and serves the three local
shell modules. No browser requests are intercepted. The HTML, course tar,
toolchain, loader and immutable disks retain the pilot's bytes. The local
fixture is for testing only. Do not expose the port or run the guest script
on the host.

| Input | Identity |
| --- | --- |
| LZ4 Fast shared revision | `c641408d890cefd0689116ddaa72a7990d62cfe2` |
| Private course revision | `280c4134abd2c26e450289fd1483c04cc3d24201` |
| Course tar SHA-256 | `2a3cbd9d22d468138a38bc771d6310d952a1a42d58b8f0ef401a07c4adc14d65` |
| Runtime receipt SHA-256 | `25bbae3215e9a134e7a845d4ee97f3c76a25f8d753911bdd17c4291834a2049e` |
| UI receipt SHA-256 | `a78c36c916480225471beaccda0bea55cb0cc024f34b48438a2e004b22dfdd4e` |

## What the comparison establishes

The original path invokes the pinned Python exercise for 38.6. The fast
path uses a real compiler, Makefile, GCC archive and symbol tools and
pkg-config. It retains the original local-header compilation and builds
a separate client against the installed package with an explicit runpath.
Both compilations happen on each Run. The first detects problems which
can be invisible to the installed consumer. The sample library alone is
prepared ahead of time. The fixed package paths in this fixture contain
no spaces. General clients must parse quoted pkg-config flags correctly.

| Probe | Required result |
| --- | --- |
| Starter, changed value, restored starter | Run prints 18, 42 and 18 respectively with ABI 1 |
| Original checked mode | Starter passes, 42 fails despite a successful Run, wrong manifest fails |
| Syntax error, unused local under strict warnings, source-only preprocessor failure | Reject before running |
| Unresolved function or nonzero exit with correct text | Reject, then recover on a valid edit |
| Wrong package version, missing public symbol | Both builds reject the altered fixture |
| Installed header corruption | Rebuild once before compiling |
| Deliberate test revision of a source header | Build once for the changed input fingerprint |
| Unapproved Makefile change | Stop before another build or execution |

The integration test boots the verified pilot before attaching a machine
adapter. It times readiness, preparation and submissions separately in
milliseconds. These are correctness runs on a shared host. Compare timings
only under matched load. The original checked mode always uses its own
temporary build and independent expected output. Its cost remains visible.
The earlier simplified preview lacked the local compilation and cannot be
used for grading.

The guest script runs only in the controlled test VM. An approved revision
is simulated by adding a newline to a header and selecting the resulting
test fingerprint. In production use a separately trusted input manifest.
Hashing files inside a guest does not protect against a hostile guest.
Never prepare mutable learner build scripts automatically. Test other
lessons, flags, compilers and library edits independently. This comparison
covers one worked example, with no claim about general C Foundry grading,
real-device timing, rights clearance or release readiness.
