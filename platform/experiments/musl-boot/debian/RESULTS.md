# Debian profile experiment results at e1eddbe

This page records the dash-only baseline. See [the console trial](ux/README.md) for the successor.
Starting revision a53f75d. See the [reproduction instructions and scope](README.md).
All generated outputs stayed in private scratch storage. Two fresh build
directories on the same x86-64 host shared the authenticated source inputs.
The experiment compares its own output. It does not establish reproducibility
of all upstream Debian builds.

| Output | Bytes | SHA-256 |
|---|---:|---|
| Supervisor | 29,808 | `785f0dced731f1fe7ffaebfada7f1d55ef0ebd369ae687432c38cb1f0446f987` |
| Boot archive | 2,544,556 | `67dd4b820b7dc39e94a44bc7f934576b3910136f726cb93c90354458e2a2d9b5` |
| Base | 19,099,648 | `fd40ae1434e2b2acd5fd4b8dc794280006aae173b8ecac16b138ad16a609cff2` |
| C development | 215,617,536 | `fbaed0eda103c67090fe3643f0f864a5272cacb2b831f1d223847f76787157bf` |
| New source inputs only | 14,571,520 | `226fd37d61269e019a66bae75341241b2a1125ba0237f01b7799fca03c7cd5d5` |

The supervisor, initramfs, disks, web files and source supplement compared
equal. The C disk also matched the original rc.2 disk. Base grew by
1,478,656 bytes from rc.2. The 206 old command links were removed. Of those
names 144 remain available in base and 145 in C development. Name coverage
is not functional parity. Review the [missing commands](unavailable.txt)
and non-POSIX shell assumptions in each course before migration.

Chromium 156 on Linux, loopback HTTP, no interception. Both profiles
passed real console and agent checks. Dynamic tini ran in a PID namespace.
The agent recovered after a timeout. The first restart test used pidof for
a shell script, received no process ID and failed to send a signal. The
corrected test validates the parent command line via procfs, then uses
the confirmed PID. Both serial services restarted. The C profile ran
pkg-config 1.8.1, make and GCC, printed "Hello, C!" and rejected invalid C.
Base had no compiler or second disk.

All four private negative test groups passed. Repository preflight passed
with the two full distribution tests skipped. The source supplement and
these checks cover only the experiment. The release hold and independent
review remain in force. No assessment of startup speed, full course
compatibility or complete distribution compliance is implied.
