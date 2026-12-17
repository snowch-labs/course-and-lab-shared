# Read-ahead and fresh-guest cache trials

One run per condition, desktop Chromium on loopback, small 6.1.195 kernel, 256 KiB immutable blocks. No claim for constrained networks or Android. Every guest tested a fresh writable sentinel before the workload. All assessed runs passed the original 38.6 script. Cold and returning browser tests are separated.

| Condition | Shell reply | First full assessment from navigation | Bodies at shell | Bodies at pass |
| --- | ---: | ---: | ---: | ---: |
| Demand | 1.49 s | 20.12 s | 7.17 MiB | 90.17 MiB |
| 19 boot blocks | 1.61 s | 19.29 s | 7.42 MiB | 90.17 MiB |
| 351 assessment blocks | 1.95 s | 15.87 s | 90.42 MiB | 90.42 MiB |
| Persistent cache fill | 1.49 s | 20.97 s | 7.17 MiB | 90.17 MiB |
| New Chromium process, one damaged cache read | 1.24 s | 19.82 s | 2.92 MiB | 2.92 MiB |
| New Chromium process, intact cache | 1.26 s | 19.14 s | 2.67 MiB | 2.67 MiB |

For the last three rows the same isolated Chromium profile persisted across complete browser restarts. Each launch creates a fresh VM and a new private write overlay. The browser Cache API holds immutable block bodies indexed by SHA-256. All hits are rechecked for size and digest. The damaged read returned a simulated short body before validation. It was rejected, evicted and refetched. There were 349 valid hits on that run and 350 on the clean restart. No RAM, clock or entropy was restored from a snapshot.

The training sets use the first distinct blocks observed before each milestone of an independent 4.15 run against the exact same disk. The machine and kernel changed for evaluation. This is deliberately a transfer test. The extra quarter MiB on the full profile illustrates why a production plan must be bound to both kernel and disk revisions. The interrupted compiler profile injected a failure on the first speculative fetch of a 250-block plan. Demand loading recovered and two real Hellos ran. The first result arrived at 4.51 s including navigation and 65.42 MiB. That trial did not assess Chapter 38.

Prefer demand reads for shell users. Trigger toolchain preparation only when the chosen lesson or an explicit learner action justifies its cost. Persistent caching mainly reduced bandwidth here. Further work should bound storage, handle quota refusal and cache eviction, verify cancellation and test multiple live guests before considering a production implementation.
