# Is Debian or GCC the source of the wait?

The most useful intervention in the RV64 userspace trials was to prepare Python's standard library. No lesson, answer, library or student program was compiled ahead of time.

## Isolate the cost of imports

Two fresh Chromium processes per image in the indicated order. Every guest used the time-counter build, the new BBL, the same small Linux 6.1.195 kernel, 256 MiB RAM and verified 256 KiB reads. No concurrent kernel build. Medians below span two observations each. The diagnostic sequence runs two GCC Hellos, imports argparse, subprocess, pathlib and tempfile twice in separate Python processes, then runs the actual Chapter 38.6 checker once. The final column includes the whole sequence. Do not compare it with a direct-to-lesson measurement.

| Guest | Shell | First GCC command | First imports | Repeat imports | Checker after imports | Whole sequence |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Reduced Alpine | 1.45 s | 4.82 s | 3.20 s | 2.21 s | 13.67 s | 27.83 s |
| Debian | 1.62 s | 4.79 s | 15.29 s | 1.60 s | 11.12 s | 36.81 s |
| Debian with standard library bytecode | 1.75 s | 4.59 s | 2.62 s | 1.61 s | 10.93 s | 23.56 s |

All six runs passed. First imports fell by about 83% on the same Debian package set. The follow-up import times are essentially the same. The prepared image added about 11 MiB of files, moving the ext2 capacity from 288 to 304 MiB. Total response bodies through the assessment went from 76.90 to 76.15 MiB and peak summed renderer RSS stayed near 646 MiB. Changes in block packing affect demand traffic. Do not count on a bandwidth saving. Alpine uses different compiler and C library versions, so comparing those rows cannot isolate libc effects.

The local Debian test assembled 67 pinned packages using the riscv64 main index covered by the retained trixie InRelease. This is a custom subset with a separate musl loader for init. CPython 3.13.5-2+deb13u5 on the build host compiled the matching guest library sources with fixed paths, a deterministic hash seed, timestamp 1700000000 and source lengths. The generated cache belongs to the same verified read-only image as its sources. No host bytecode was copied from site-packages. The exact images reproduced locally.

| Image | SHA-256 |
| --- | --- |
| Reduced Alpine | 4492e975ecadb84c94af60e2adfabee6965a472a3807eab2b0b7b2982860a99a |
| Debian | 9d342d6630172a9dcf07bf64ade426cdeb040c5a4c67f57a9e70b5aee7121b9d |
| Debian with bytecode | 1b065bc356bb58db4984fe2ae8e38a9ecd7222e0edcf39c837f846dcb41c18f5 |

## Transfer to v64

The pinned rc.4 C development SquashFS contains 585 Python source files and zero pyc files. The base disk contains neither. This makes Python initialisation worth testing separately from CPU architecture. The test below includes transfer and installation in the measured interval and leaves the course and candidate untouched.

The actual rc.4 candidate was read back from the private cache. The verifier checked all four inventories and 172 package records before staging on loopback. Offline SHA-256 `04fcd4423d225d4009cb6cccdfb168aa4f8ee20d8efced51900f694cec6dca97`. The local experiment used the exact Python 3.11 interpreter and source modules from that disk. A host build imported the four modules above, captured their standard library working set, then compiled 51 modules twice with fixed filenames and checked source hashes. Both raw tar files were 1,679,360 bytes with SHA-256 `ea12d16dac168235d06bf07c8451fd91f7a66c7ee30943517c8bb94af44c6210`. There is no course code in this cache.

Each fresh Chromium session used the unmodified C development profile and installed the same private course through 9p. In the experimental sessions a digest-checked additional file was sent over 9p, extracted to temporary storage and selected through PYTHONPYCACHEPREFIX. The standard library sources remain available. No cache survived the VM. The script checked that a cache file was present. It did not count individual Python cache hits.

| Run order | Shell reply | Transfer and installation of cache | Assessment command | Navigation to pass |
| --- | ---: | ---: | ---: | ---: |
| Cache | 7.395 s | 1.658 s | 36.342 s | 47.713 s |
| Unmodified | 7.230 s | — | 42.620 s | 52.070 s |
| Unmodified | 7.390 s | — | 43.333 s | 52.682 s |
| Cache | 7.190 s | 1.366 s | 35.777 s | 46.385 s |

All four original assessments passed. The median went from 52.376 to 47.049 seconds, saving 5.327 seconds (10.2%). The extra 1.60 MiB increased total response bodies from 85.74 to 87.34 MiB. Median peak sampled renderer RSS was 906 versus 895 MiB. Do not infer a memory benefit from two runs. The result measures navigation straight into the original assessment. Unlike the RV64 imports experiment there were no prior Hello commands or imports.

This is a limited improvement. The assessment still requires over 35 seconds after preparation. Retain the prepared edit path. Before making any change to the release, test a smaller cache and an in-image variant on real devices, check import invalidation after source updates, compare against the existing compiler preparation and profile the remaining Python, library build and link work. Bind any cache to the interpreter, source, flags and guest digests. Include the build recipe, corresponding Python sources and notices in the release review. Keep the cache out of the base profile.
