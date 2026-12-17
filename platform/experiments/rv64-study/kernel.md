# Kernel and firmware trials

## First compatibility result

With the read-only 256 KiB block bridge, a purpose-built Linux 6.1.195 kernel reached a Bash reply. The guest reported the expected kernel and RISC-V machine type. It passed both Hello compilations, both original library assessments, the library build and both prepared client runs on the unchanged Alpine disk. This was the first functional check. See the controlled series and rebuild below.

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

## Rebuild and firmware checkpoint

The [controlled comparison](performance.md) is complete. A fresh extraction from the pinned Linux archive, the same config and stable build identity produced an identical 6.1.195 Image and config. Both digests match the table above. This measures local repeatability with one toolchain.

A second firmware route rebuilt BBL twice from riscv-pk revision `ac2c910b18c3e36cfd85080472e78ad2fe484325` with the demo's patch, explicit stack and thread register reads for Clang, an empty payload and a separate kernel. Both new binaries have SHA-256 `8fe84de5e3cb80929948aeba779951ab60efb5509f809706bb3e700231f1033e`. The archive used for the checkout hashed to `f24a34defd6e04ff9ef1d1b9d2a86b4b8bf5f97283f646c15d6a6c8a5039f126`. The new firmware and 6.1.195 reached the original assessment pass in 19.71 s from navigation on the full Alpine disk. This establishes a replacement path. Reproduction of the historic firmware remains open.

Before shipping anything, check the provenance and terms of each patch, firmware input, linked runtime and generated object. Retain applicable Regents, Batten and floating-point notices. The local builds confer no release clearance.

## Security configuration

Enabled strong stack protection, seccomp, fortified source checks, SLUB with randomised and hardened freelists and hardened usercopy. Confirmed the generated symbols. Seccomp filtering was absent in the resulting configuration. Networking, modules, SMP and address randomisation remain out of scope for this diagnostic kernel.

The kernel grew from 2,628,608 to 2,728,960 bytes. Two fresh browsers on the reduced Alpine disk and rebuilt BBL passed the same sequence as the [userspace comparison](python.md). Shell and whole sequence medians were 1.36 and 26.40 seconds, compared with 1.45 and 27.83 seconds on the smaller build. Peak summed renderer RSS was 677 versus 676 MiB. These samples show no obvious need to give up these protections for performance. They do not demonstrate a speedup or establish sufficient hardening for distribution.

Private Image SHA-256 is `f36cd4ed613a7f414bf348c7ade85a5621f0252cf74c4d7044050ecabd4c0ee1`. Config SHA-256 is `bb04a1b1c836d76a4e4a014d8c28257aa18b6a99806888666cb3f11b0207f428`.

A fresh source extraction and second build matched both the larger kernel and its config byte for byte. The make job was resumed in that fresh tree after its parent process stopped. Both files were compared directly with the first build. This verifies local repeatability with pinned inputs. Rebuilding upstream package binaries, boot security and portable timing remain separate questions.
