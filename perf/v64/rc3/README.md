# Read-ahead validation for a possible rc.3

Branch perf/v64-startup-investigation, starting at 8ce899a. Private
performance experiments on the immutable rc.2 archive. No release build,
checkpoint, public hosting or change to a consuming course is involved.

## Status

The [initial read-ahead](../working-set/README.md) could abort on a dropped
speculative fetch. The validation loader disables speculation for the VM
after a transport failure, removes only the failed promise and lets the
ordinary demand path fetch and verify that part once. A concurrent demand
shares that retry. Invalid lengths or hashes remain fatal. A different
manifest pin disables both plans. The GCC phase is a one-shot queue
triggered at the first requested build. No requests are issued on site entry.

14 synthetic cases over loopback HTTP passed with one or two demand
readers racing or following speculation. The tests include a dropped
body, HTTP 503, bad digest, truncated response, failed recovery, corrupt
recovery and success. These checks cover the generated disk reader.

First control with extra kernel logging and CPU sampling reached Linux
version at 9.185 s, init at 25.796 s and shell at 43.486 s. Setting
nr_cpus=1 reached shell at 40.013 s. Wait for a closing control before
attributing differences. Remaining work includes the synchronous translation
probe, five fresh and five warm runs, the pinned private course regression,
the release inventory audit and the independent licensing decision.

## Kernel and CPU decision

[Four profiles](profile.jsonl) in run order, seconds after browser launch.
All four completed a fresh boot and two real GCC invocations.

| Setting | Linux version | /init | First disk read beyond headers | Shell | First C | Worst 50 ms timer delay |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Default | 9.185 | 25.796 | 32.923 | 43.486 | 54.316 | 291 ms |
| nr_cpus=1 | 8.313 | 24.631 | 30.589 | 40.013 | 49.866 | 198 ms |
| Synchronous translation | 7.762 | 22.038 | 27.785 | 37.837 | 48.106 | 203 ms |
| Default | 7.184 | 21.377 | 27.391 | 37.385 | 48.151 | 113 ms |

Keep normal CPU settings. Both variants lie inside the control shell
range, and synchronous publication raised p95 timer delay to 42 ms
versus 30–32 ms. A faster closing control and concurrent preparation
during the first run prevent attributing the apparent gains to either
setting. The early interval includes firmware and kernel decompression.
Serial markers cannot separate them. The new loader built identically
twice. The export audit matched 275 base and 156 C source files, 334
notices/build files, eight runtime files including reassembled disks,
six archive-only components and the original index against the pinned
inventory. The exported index retained the NetBSD acknowledgement.
This is technical evidence only. The independent licence decision stays open.

Next compare five cold/warm pairs per arm, split read-ahead by workload,
measure actual page use, exercise multiple guests and verify the course.

## Expanded validation in progress

First eight observations saved in the private run directory. At 80 ms /
50 Mbps the first cold result fell from 70.381 to 59.779 s while shell
time increased from 45.859 to 46.812 s. On loopback the second cold pair
favoured demand loading by 4.205 s through shell. Across both candidate
pairs all 139 scheduled parts had been requested by first GCC output.
Historical metadata downloads and archive verification overlapped this
expanded matrix. Do not interpret its small differences as causal.

Still to complete the matrix, boot-only and GCC-only arms, course
regression, shared cache and teardown probes. Keep both hosting PRs
and all publication blocked during the separate source correction.
