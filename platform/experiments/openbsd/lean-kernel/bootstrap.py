"""Private config(8) bootstrap for Debian amd64. Never part of the guest."""
from pathlib import Path
import os
import subprocess
import sys
import configure

build = configure.build


def bootstrap(inputs, packages, dest):
    if dest.is_relative_to(configure.HERE.parents[3]):
        raise ValueError("Use private scratch outside Git")
    build.verify(inputs, direct=True)
    pins = (configure.HERE / "host.sha256").read_text().splitlines()
    for pin, name in map(str.split, pins):
        build.check(packages / Path(name).name, pin)
    dest.mkdir(mode=0o700)
    for _, name in map(str.split, pins):
        subprocess.run(["dpkg-deb", "-x", packages / Path(name).name, dest / "host"], check=True)
    build.unpack(inputs / "src.tar.gz", dest, ["usr.sbin/config"])
    root = dest / "usr.sbin/config"
    bins = dest / "host/usr/bin"
    env = dict(PATH="/usr/bin:/bin", LC_ALL="C", M4=str(bins / "m4"), TMPDIR=str(dest))

    def run(*args):
        subprocess.run(args, cwd=root, env=env, check=True)

    run(bins / "byacc", "-d", "-b", "gram", "gram.y")
    (root / "gram.h").write_bytes((root / "gram.tab.h").read_bytes())
    run(bins / "flex", "-o", "scan.c", "scan.l")
    # The generator runs on Linux, which does not implement OpenBSD pledge.
    # MAKE_BOOTSTRAP excludes the UKC editor and kvm. This only processes
    # private, authenticated kernel configuration inputs.
    run("gcc", "-std=gnu11", "-D_GNU_SOURCE", "-DMAKE_BOOTSTRAP", "-Dpledge(a,b)=0",
        "-I" + str(dest / "host/usr/include"), "-include", "sys/sysmacros.h",
        "-include", "bsd/err.h", "-include", "bsd/string.h", "-include", "bsd/stdlib.h",
        "-include", "bsd/unistd.h", "-I.", "-o", dest / "config", "files.c",
        "gram.tab.c", "hash.c", "main.c", "mkheaders.c", "mkioconf.c", "mkmakefile.c",
        "mkswap.c", "pack.c", "scan.c", "sem.c", "util.c", "-l:libbsd.so.0")


if __name__ == "__main__":
    os.umask(0o077)
    bootstrap(*[Path(x).resolve() for x in sys.argv[1:]])
