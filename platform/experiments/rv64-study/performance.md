# Same-disk RV64 measurements

## Paired kernel comparison

Three fresh Chromium 156 processes per kernel on shared Linux x86-64, four CPUs, loopback HTTP. Same TinyEMU build, 256 MiB guest RAM, patched upstream BBL, uncompressed 352 MiB Alpine image, verified 256 KiB blocks, private writable sectors and identical original Chapter 38.6 assessment. No checkpoints, external requests or precomputed solutions. Ordered new–old, old–new, new–old. Some host-side research and small builds ran alongside the serial guest trials. Treat small differences as indicative.

| Median measurement | Demo 4.15 | Small 6.1.195 |
| --- | ---: | ---: |
| Navigation to shell reply | 1.31 s | 1.37 s |
| Download through shell | 8.68 MiB | 7.17 MiB |
| Navigation through first Hello | 6.11 s | 6.54 s |
| First compile and execute | 4.29 s | 4.91 s |
| Repeat compile and execute | 1.77 s | 1.96 s |
| Full assessment after two Hellos | 12.67 s | 14.44 s |
| Repeat full assessment | 11.44 s | 13.05 s |
| Prepare the library | 4.91 s | 5.83 s |
| Run prepared client | 5.02 s | 5.43 s |
| Repeat prepared client | 4.75 s | 5.45 s |
| Peak summed renderer RSS | 685 MiB | 680 MiB |

Both passed all commands. A new kernel alone is unlikely to explain the earlier gap of tens of seconds. Versions, compilers and kernel configurations differ. The strongest observed effect on time to prompt was replacing eager whole-image inflation. The first compilation then had more demand reads. Compared with the old eager 4.15 pilot the same-kernel navigation-to-Hello median still improved from 8.20 to 6.11 seconds, while its compile command grew from 2.24 to 4.29 seconds.

## Direct assessment and block size

One fresh 6.1.195 guest per condition, no other compilation before the assessment. Browser elapsed time includes setup, an identity and isolation probe, command delivery, compilation, installation, export and pkg-config checks and the final reply.

| Block | Shell | Navigation to pass | Total encoded bodies | Peak renderer RSS |
| --- | ---: | ---: | ---: | ---: |
| 64 KiB | 1.52 s | 23.00 s | 71.80 MiB | 646 MiB |
| 256 KiB | 1.49 s | 20.12 s | 90.17 MiB | 678 MiB |
| 1024 KiB | 1.15 s | 17.64 s | 119.67 MiB | 746 MiB |

Bigger reads helped on loopback but cost almost 48 MiB extra at the extremes. Avoid choosing a default until measuring constrained networks. These times and RSS estimates are for this desktop environment. No tablet or mobile network claim.
