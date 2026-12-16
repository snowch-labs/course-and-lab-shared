"""Adapt only the pinned private trial harness in an ephemeral directory."""
import argparse
import contextlib
import gzip
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from relink import HERE, PINS, build, check_layout
from verify_trials import site_check

BASE = HERE.parent
BOOT = "416737c933c4c381446b43bca6b47fce20bf3ba6c7a6c1317eada1270aa974d1"
BRIDGE = "002c5bb36a477bf4d6674e23ebd4d124525eb132fb94f0280bbc424e1d566f1b"
SIGNED = "44c203162335dc90bc253cd4ee01b24c29e0d0a700c332f29fd5febb0729d431"
# For this exact emulated PCI topology only. Device 31 functions 0 and
# 2 use config ports cf8/cfc. Route PIRQ A to IRQ 10, advertise the same
# line, set AHCI BAR5 to 0xfebf0000 and enable memory and bus mastering.
Q35 = """
  const stub = [0xfa, 0xfc];
  function pci(fn, offset, bytes) {
    stub.push(0xba,0xf8,0x0c,0,0, 0xb8,offset,0xf8|fn,0,0x80, 0xef,
              0xba,0xfc,0x0c,0,0);
    if (bytes.length === 1) stub.push(0xb0, bytes[0], 0xee);
    else stub.push(0xb8, ...bytes, 0xef);
  }
  pci(0, 0x60, [10]);
  pci(2, 0x3c, [10]);
  pci(2, 0x24, [0,0,0xbf,0xfe]);
  pci(2, 0x04, [6]);
  stub.push(...image.slice(34, 47));
  // Leave the original stack, return address and boot arguments alone.
  const offset = 512;
  if (offset < 256 + 4 * records.length || offset + stub.length > start - base)
    throw Error('Bootstrap outside reserved space');
  words(28, [base + offset]);
  image.set(stub, offset);
  return image.buffer;"""


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("Unexpected harness layout for " + old)
    return text.replace(old, str(new))


def adapt(profile, no_rom):
    pin = PINS[profile]
    build.check(BASE / "boot.cjs", BOOT)
    build.check(BASE / "multiboot.mjs", BRIDGE)
    boot = (BASE / "boot.cjs").read_text()
    bridge = (BASE / "multiboot.mjs").read_text()
    for old, value in (
        (SIGNED, pin["raw"]), ("0x2c5c000", pin["symbols"]), ("4917936", pin["size"]),
        ("sectionTable + 16", "sectionTable + 15"), ("17 * 64", "16 * 64"),
        ("[12, 13, 14, 15]", "[12, 13, 14]"), ("0x1a92000", pin["entropy"][0]),
        ("0xa418", pin["entropy"][1]),
        ("[[0, 0x16017b5], [0x1602000, 0x49a418], [0x1a9d000, 0x6ddb0]]", pin["loads"]),
    ):
        bridge = once(bridge, old, value)
    boot = once(boot, build.KERNEL_GZIP, pin["gzip"])
    boot = once(boot, "4917936", pin["size"])
    boot = once(boot, "const record = {guest,",
                f"const record = {{guest, privateKernel: '{profile}', romFree: {str(no_rom).lower()},")
    if no_rom:
        bridge = once(bridge, "return image.buffer;", Q35)
        boot = once(boot, "js, wasm, bios, vga, payload", "js, wasm, payload")
        boot = once(boot, ", 'seabios.bin', 'vgabios.bin'", "")
        boot = once(boot, "bios: {buffer: bios}, vga_bios: {buffer: vga},", "")
        boot = once(boot, "if (req.url === '/favicon.ico')",
                    "if (req.url.endsWith('bios.bin')) throw Error('Unexpected ROM request');"
                    " if (req.url === '/favicon.ico')")
    return boot, bridge


def prepare(site, kernels, profile, no_rom, work):
    boot, bridge = adapt(profile, no_rom)
    kernel = kernels / (profile + ".bin")
    build.check(kernel, PINS[profile]["gzip"])
    packed = kernel.read_bytes()
    raw = gzip.decompress(packed)
    if hashlib.sha256(raw).hexdigest() != PINS[profile]["raw"]:
        raise ValueError("Raw kernel mismatch")
    check_layout(raw, PINS[profile])
    (work / "kernel.bin").write_bytes(packed)
    (work / "boot.cjs").write_text(boot)
    (work / "multiboot.mjs").write_text(bridge)
    for name in ("initialisation.cjs", "sector-cache.mjs", "cpu.mjs"):
        (work / name).symlink_to(BASE / name)
    assets = ["cd", "iso.json", "profiles.mjs", "c-dev.json", "v86.wasm", "libv86.mjs"]
    if not no_rom:
        assets.extend(["seabios.bin", "vgabios.bin"])
    for name in assets:
        (work / name).symlink_to(site / name)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("inputs", "site", "kernels"):
        parser.add_argument(arg, type=lambda s: Path(s).resolve())
    parser.add_argument("profile", choices=sorted(PINS))
    parser.add_argument("--no-rom", action="store_true")
    args = parser.parse_args()
    with contextlib.redirect_stdout(sys.stderr):
        build.verify(args.inputs, direct=True)
        site_check("direct", args.site, (args.inputs / "bsd").read_bytes())
    if Path(tempfile.gettempdir()).resolve().is_relative_to(HERE.parents[3]):
        raise ValueError("Use private scratch outside Git")
    with tempfile.TemporaryDirectory() as tmp:
        prepare(args.site, args.kernels, args.profile, args.no_rom, Path(tmp))
        subprocess.run(["node", Path(tmp) / "boot.cjs", tmp, "direct"], check=True)
