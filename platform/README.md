# Lab platform

Shared platform for running real software on emulated machines in the
browser, for all labs. See the [design brief](../docs/platform-design-brief.md)
and the guide's standard "Use real software for the concept being taught".

## Lab migration

Follow the [v64 requirement](../docs/course-design-guide.md#use-v64-for-browser-guests)
when creating a lab in `snowch-labs` or moving one from `snowch`. Existing
labs adopt the requirement at migration. The planned order is

1. `c-foundry`. Verify compilation, diagnostics and a saved edit across lessons.
2. `cuda-python-lab` and `cuda-cpp-lab`. Check a known program result in each
   language and identify which behaviour the device simulator models.

For the first migration, the [C development layer](c-dev/) provides a
[published v64 C prerelease](https://github.com/snowch-labs/course-and-lab-shared/releases/tag/v0.1.0-rc.2)
with GCC, Clang, Make, GDB and pkg-config. Follow the [migration guide](../docs/migrating-a-lab.md)
and [static export instructions](distribution/rc2/README.md) before adoption.

Pin the exact shared v64 revision and guest image hashes in each lab. Under the
[exception for another processor](../docs/course-design-guide.md#exception-a-course-that-teaches-another-processor),
pin the runtime's release and its inventory hash instead. Test
a cold boot, restore, reset and a complete lesson in the browser. Regenerate
snapshots whenever the machine or image changes. Review licences, copyright
notices and matching sources before committing dependencies or serving binaries.

The [v64 experiment](docs/spike-v64.md) records feasibility. Legacy emulator
references in the build and reports describe earlier work. They do not
authorize additional emulator choices for new labs.

## GPU simulation

Use [snowch-labs/gpu-simulator-runtime](https://github.com/snowch-labs/gpu-simulator-runtime)
for simulated GPU execution. Pin a reviewed revision and check its licence
and notices separately. The former shared GPU build is retired. Do not
restore its recipes or CUDA interface files from older branches.

## Components

| Directory | Layer in the brief | Contents |
| --- | --- | --- |
| `guest/` | Machine (4.1), software catalogue (4.3) | Reproducible build of the Linux guest image and its tests |
| [`distribution/`](distribution/README.md) | Machine (4.1) | Reviewed v64 and guest build inputs, package notices and private verification |
| `scenario/` | Topology (4.2) | Scenario format, validator and compiler to guest setup scripts |
| `shell/` | Course app shell | Shared execution environment manager (worker or machine backend), header controls, runner panel, Settings panel, offline release and service worker, and the Manuals control; see its [README](shell/README.md) |
| `docs/` | | Spike reports with measurements, and decisions |
| [`licence-check/`](licence-check/README.md) | | The licence check every course runs in CI: served files against the course's inventory, sources of copyleft files, notices and the reporting route (LC-27) |
| [`tools/repo-setup/`](tools/repo-setup/README.md) | | Script that checks or sets the standard GitHub settings of a course, runtime or sandbox repository |

Build outputs (kernels, images, emulator binaries) are not committed.
