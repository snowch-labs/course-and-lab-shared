# Kernel and firmware trials

## First compatibility result

With the read-only 256 KiB block bridge, a purpose-built Linux 6.1.195 kernel reached a Bash reply. The guest reported the expected kernel and RISC-V machine type. It passed both Hello compilations, both original library assessments, the library build and both prepared client runs on the unchanged Alpine disk. This is a preliminary success. The controlled series and independent rebuild are outstanding.

The first firmware change did fail. Debian OpenSBI 1.6-1 generic fw_jump plus the same 6.1.195 kernel gave no serial prompt within 20 seconds. This is a compatibility failure for this combination. The machine exposes a TinyEMU device tree, HTIF, PLIC, CLINT and virtio consoles. Boot success with the older patched BBL does not imply support for generic firmware, UEFI, U-Boot or arbitrary OS installers.

| Private input | SHA-256 |
| --- | --- |
| Linux 6.1.195 source, same as rc.4 | 4fc0d60867bad992a0e23f419bb9957b45b5f6d4710c32f69d75b5a3f106e9dc |
| RV64 size-optimised config | 1c0b657b4148d26aeb621c175a6bea6eacf117d08c67c71389eb9194b7ab828f |
| Initial 6.1.195 raw kernel | 3bf5c7b98228a3160e391f9cffea8430408525180d5a6ad1d38660a622263ea2 |
| BBL, from upstream TinyEMU demo | 293610cea7af6c75e4a8337e16c0d62834becbf31ffd9cca35e0c211602349db |
| OpenSBI generic fw_jump | fef40f6ab4ba237328178f02afbb30e4053b548b637f25384ff399ed3e5551e0 |
| Uncompressed guest disk | f58cb85f6d2ed8df7160c8eb1c5086de233b5d35ba94a389ae87efeec6a00829 |

Use a private Linux amd64 work directory with Clang 19.1.7, LLD 19.1.7 and Debian binutils-riscv64-linux-gnu 2.44-3. The tool inputs and OpenSBI package matched the retained signed Debian trixie indexes. The configuration starts with tinyconfig, enables RV64, SBI v0.1 compatibility, compressed instructions, hardware floating point, virtio MMIO, block and console, ext2, Bash and Python syscall support. The first small build omits networking, modules, SMP and seccomp. It is a diagnostic kernel. A viable general lab kernel will need a separate feature and security review. Keep the current distribution hold and v64-only shared runtime unchanged.
