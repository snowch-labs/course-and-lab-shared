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

The pinned rc.4 C development SquashFS contains 585 Python source files and zero pyc files. The base disk contains neither. This makes Python initialisation worth testing separately from CPU architecture. A private test using the existing guest will count cache transfer and installation in the measured interval. Keep the original checker and course contents unchanged.
