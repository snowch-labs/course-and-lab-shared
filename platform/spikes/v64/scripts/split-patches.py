#!/usr/bin/env python3
"""Split the spike's cumulative changes (a copy of the final files in FINAL)
into four stacked commits on the patched worktree's branch, then export
them with git format-patch into ../patches. Each stage's files are derived
from the final files by removing the later stages' pieces."""
import os, shutil, subprocess, sys

FINAL = sys.argv[1]
TREE = "/home/user/platform-build/v64/patched"
OUT = "/home/user/platform-build/v64/patches"
TRAILER = "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"

def final(path):
    with open(os.path.join(FINAL, path)) as f:
        return f.read()

def cut(text, piece, replacement=""):
    assert text.count(piece) == 1, (piece[:60], text.count(piece))
    return text.replace(piece, replacement)

def original(path):
    return subprocess.run(["git", "show", "HEAD:" + path], cwd=TREE, check=True,
                          capture_output=True, text=True).stdout

def write(path, text):
    with open(os.path.join(TREE, path), "w") as f:
        f.write(text)

def commit(message, paths):
    subprocess.run(["git", "add"] + paths, cwd=TREE, check=True)
    subprocess.run(["git", "commit", "-q", "-m", message + TRAILER], cwd=TREE, check=True)

# ---- pieces of later stages -------------------------------------------------
SOCKETS_PLATFORM = [
    ("""    // `cpu_sockets` sockets (default 1) of `cpu_cores` / `cpu_sockets` cores,
    // one thread per core. CPUID, fw_cfg, CMOS and the MADT all read the core
    // count from here.
""", """    // One socket, `cpu_cores` cores, one thread per core. CPUID, fw_cfg, CMOS
    // and the MADT all read the core count from here.
"""),
    ("""    const sockets = settings.cpu_sockets === undefined ? 1 : settings.cpu_sockets;
    const cores_per_socket = cores / sockets;
    // (APIC IDs are the core numbers: with more than one socket the cores of
    // a socket must be a power of two, so the socket is the APIC ID shifted)
    if(!Number.isInteger(sockets) || sockets < 1 || !Number.isInteger(cores_per_socket) ||
        sockets > 1 && (cores_per_socket & cores_per_socket - 1) !== 0)
    {
        throw new Error("cpu_sockets must divide cpu_cores into sockets of 1, 2, 4 or 8 cores, got " +
            sockets + " sockets for " + cores + " cores");
    }
""", ""),
    ("""            sockets,
            cores_per_socket,
""", """            sockets: 1,
            cores_per_socket: cores,
"""),
    ("package_shift: Math.ceil(Math.log2(cores_per_socket)),", "package_shift: Math.ceil(Math.log2(cores)),"),
]
PCIE_CPU = [
    ('import { check_pcie_tree, create_pcie_tree } from "./pcie_switch.js";\n', ""),
    ("""        // switches and configuration-only endpoints behind root ports (src/pcie_switch.js)
        if(settings.pcie_tree)
        {
            const ports = this.devices.pcie_root_ports || [];
            const taken = new Set(ports.filter(port => port.has_card()).map(port => port.number));
            check_pcie_tree(settings.pcie_tree, ports.length, taken);
            this.devices.pcie_tree = create_pcie_tree(this, settings.pcie_tree);
        }

""", ""),
]
SOCKETS_CPU = [
    ("    this.apic_set_core_count(count);\n    this.set_cores_per_package();\n", "    this.apic_set_core_count(count);\n"),
    ("    this.apic_set_core_count(this.cores.length);\n    this.set_cores_per_package();\n", "    this.apic_set_core_count(this.cores.length);\n"),
    ("""/** The cores of each package (CPUID's topology leaves), from the platform's sockets */
CPU.prototype.set_cores_per_package = function()
{
    const topology = this.platform.topology;
    if(topology.sockets > 1)
    {
        this.wm.exports["apic_set_cores_per_package"](topology.cores_per_socket);
    }
};

""", ""),
]
DTS = final("v86.d.ts")
DTS_PCIE = [DTS[DTS.index("/** A configuration-space-only PCI Express endpoint"):DTS.index("export interface V86Options {")],
            DTS[DTS.index("\n    /**\n     * machine_type \"q35\" only: PCI Express switches"):DTS.index("    }[];\n") + len("    }[];\n")]]
DTS_SOCKETS = DTS[DTS.index("\n    /**\n     * Sockets (packages)"):DTS.index("    cpu_sockets?: number;\n") + len("    cpu_sockets?: number;\n")]

def apply(text, pairs):
    for old, new in pairs:
        text = cut(text, old, new)
    return text

def stage_files(stage):
    """file -> content for stage 0 (initrd), 1 (numa), 2 (sockets), 3 (pcie)"""
    files = {"src/kernel.js": final("src/kernel.js")}
    if stage >= 1:
        platform = final("src/platform.js")
        if stage < 2:
            platform = apply(platform, SOCKETS_PLATFORM)
        files["src/platform.js"] = platform
        files["src/acpi_tables.js"] = final("src/acpi_tables.js")
        starter = final("src/browser/starter.js")
        worker = final("src/browser/cpu_worker.js")
        dts = DTS
        if stage < 3:
            starter = cut(starter, "    settings.pcie_tree = options.pcie_tree;\n")
            worker = cut(worker, ' "pcie_tree": o.pcie_tree,')
            for piece in DTS_PCIE:
                dts = cut(dts, piece)
        if stage < 2:
            starter = cut(starter, "    settings.cpu_sockets = options.cpu_sockets;\n")
            worker = cut(worker, ' "cpu_sockets": o.cpu_sockets,')
            dts = cut(dts, DTS_SOCKETS)
        files["src/browser/starter.js"] = starter
        files["src/browser/cpu_worker.js"] = worker
        files["v86.d.ts"] = dts
        tests = final("tests/devices/acpi_tables.js")
        if stage < 2:
            tests = cut(tests, tests[tests.index('test("cpu_sockets: the topology'):tests.index('test("Q35: invalid machine types')])
        files["tests/devices/acpi_tables.js"] = tests
    if stage >= 2:
        for f in ["src/rust/cpu/apic.rs", "src/rust/cpu/instructions_0f.rs", "src/rust/cpu/topology.rs", "gen/state_layout.js"]:
            files[f] = final(f)
        cpu = final("src/cpu.js")
        if stage < 3:
            cpu = apply(cpu, PCIE_CPU)
        files["src/cpu.js"] = cpu
    if stage >= 3:
        files["src/pcie_switch.js"] = final("src/pcie_switch.js")
        files["Makefile"] = final("Makefile")
    return files

MESSAGES = [
    """kernel: load the initrd above the kernel's init_size

The bzImage loader put the initrd at a fixed 64 MiB. A kernel whose
pref_address + init_size reaches above that (Ubuntu 24.04's 6.8 generic
kernel: 0x1000000 + 0x4095000, about 80.6 MiB) overwrites the initrd while
it decompresses itself ("Initramfs unpacking failed: uncompression error").
Place the initrd at the first MiB boundary above the kernel's in-place
decompression area (still 64 MiB for small kernels) and fail clearly if it
does not fit in RAM or initrd_addr_max.""",
    """platform: NUMA nodes (settings.numa) as ACPI SRAT and SLIT

New option numa: { nodes: [{ cpus, memory_size }], distances }. Every
core belongs to one node, the nodes' RAM adds up to memory_size and is
handed out from address 0, distances default to 10/20. Validated in
create_platform (needs ACPI; RAM above 4 GiB not covered). Tests in
tests/devices/acpi_tables.js (tables as installed by the loader, invalid
layouts). The SRAT has a
local APIC affinity entry per core and a memory affinity entry per node
with RAM; the SLIT has the distance matrix. Off (no tables) when numa is
not given.

Without cpu_sockets (next patch) the cores of all nodes still share one
package and one L2 in CPUID; Linux then warns (topology_sane) when a node
boundary splits that cache.""",
    """cpu: sockets (settings.cpu_sockets) in CPUID's topology leaves

New option cpu_sockets (default 1): the cores are split into that many
packages of a power-of-two number of cores. APIC IDs stay the core
numbers, so the package is the APIC ID shifted right by
log2(cores_per_socket). CPUID leaf 1 (logical processor count), leaf 4
(cores sharing a cache, cores per package) and leaves 0xB/0x1F (core level
shift and count) report the cores per package instead of all cores
(rust: topology::apply takes the per-package count; apic.rs keeps it in
CORES_PER_PACKAGE, registered in gen/state_layout.js so state saves it).
The MADT is unchanged (one entry per APIC ID). Tests: a Rust test of
two packages of four cores (topology.rs) and platform validation in
tests/devices/acpi_tables.js.""",
    """pcie: switches and configuration-only endpoints (settings.pcie_tree)

New option pcie_tree (q35): per root port either a PCI Express switch
(an upstream port, one downstream port per endpoint; default IDs PLX PEX
8747) or a single endpoint. Endpoints are a type 0 header with the given
vendor/device/class/revision/subsystem and a PCI Express capability
(link speed/width); they have no BARs, no interrupt and no function: they
exist for lspci and lstopo. The switch ports are generic type 1 bridges
routed by src/pci.js like the root ports. Not hot pluggable.

Not solved here: the NUMA locality of PCI devices. On x86 Linux takes a
PCI device's node from its host bridge's _PXM only; there is one host
bridge, so every device's numa_node is -1. (A _PXM on the root ports'
ACPI devices was tried and has no effect.) Placing devices under different
nodes needs a second host bridge (a pxb-pcie-like extra root bus), which
this patch does not attempt.""",
]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for stage, message in enumerate(MESSAGES):
        files = stage_files(stage)
        for path, text in files.items():
            write(path, text)
        commit(message, list(files))
    # the work tree must now equal the final files
    for root, _, names in os.walk(FINAL):
        for name in names:
            rel = os.path.relpath(os.path.join(root, name), FINAL)
            with open(os.path.join(TREE, rel)) as a, open(os.path.join(FINAL, rel)) as b:
                assert a.read() == b.read(), rel
    subprocess.run(["git", "format-patch", "-q", "-o", OUT, "HEAD~4"], cwd=TREE, check=True)
    print("ok")
