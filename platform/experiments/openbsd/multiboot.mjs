// One exact GENERIC kernel, one x86-64 CPU, q35, 768 MiB, AHCI CD, COM1.
// This is the 32-bit OpenBSD handoff used by this ELF, not a generic ELF loader.
const kernelHash = '44c203162335dc90bc253cd4ee01b24c29e0d0a700c332f29fd5febb0729d431';

export async function multiboot(kernel, skipFloppy = false) {
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', kernel));
  if (Array.from(digest, x => x.toString(16).padStart(2, '0')).join('') !== kernelHash)
    throw Error('Unexpected OpenBSD kernel');

  // v64 loads one flat Multiboot v1 image. Put a page of bootstrap data
  // just below the kernel's physical address. Never persist this buffer.
  const base = 0xfff000, start = 0x1000000, symbols = 0x2c5c000;
  const end = symbols + 4917936;
  const image = new Uint8Array(end - base);
  const view = new DataView(image.buffer);
  function words(offset, values) {
    values.forEach((v, i) => view.setUint32(offset + i * 4, v, true));
  }
  const magic = 0x1badb002, flags = 0x10000;
  words(0, [magic, flags, -magic - flags, base, base, end, end, base + 32]);

  // cli, cld, mov esp, stack, mov eax, entry, call eax, hlt.
  // The kernel reads its arguments above the return address on the new stack.
  image.set([0xfa, 0xfc, 0xbc, 0, 0, 0, 0, 0xb8, 0, 0, 0, 0, 0xff, 0xd0, 0xf4], 32);
  words(35, [base + 128]);
  words(40, [start + 4096]);
  // OpenBSD bootarg32 records use byte sizes and packed 64-bit ranges.
  // Reserve low BIOS space and the top MiB for firmware. No guest disk writes.
  const records = [
    0, 72, 0, 0, 0, 0x9f000, 0, 1, 0x100000, 0, 0x2fe00000, 0, 1, 0, 0, 0, 0, 0,
    5, 44, 0, 8 << 8, 115200, 0x3f8, 0, 1843200, 0, 1, 0,
    -1, 0, 0, 0
  ];
  words(256, records);
  // Single user, cd0a, vector/environment/byte map, end, memory in KiB, bootargs.
  words(128, [skipFloppy ? 0x402 : 2, 0xa0000006, 14, end, 785408, 636, records.length * 4, base + 256]);

  // File-backed PT_LOAD regions of this pinned ELF. BSS and holes start zero.
  for (const [pos, size] of [[0, 0x16017b5], [0x1602000, 0x49a418], [0x1a9d000, 0x6ddb0]])
    image.set(kernel.subarray(pos, pos + size), start - base + pos);
  const entropy = start - base + 0x1a92000;
  crypto.getRandomValues(image.subarray(entropy, entropy + 0xa418));

  // Preserve the ELF metadata, compact type information, symbols and strings
  // expected immediately after BSS. Offsets are relative to the copied header.
  const elf = new DataView(kernel.buffer, kernel.byteOffset, kernel.length);
  const sectionTable = elf.getUint32(40, true);
  const out = symbols - base;
  image.set(kernel.subarray(0, 64), out);
  words(out + 32, [0, 0, 64, 0]);
  words(out + 54, [0]);
  image.set(kernel.subarray(sectionTable, sectionTable + 16 * 64), out + 64);
  let next = 17 * 64;
  for (const index of [12, 13, 14, 15]) {
    const header = out + 64 * (index + 1);
    const offset = view.getUint32(header + 24, true);
    const size = view.getUint32(header + 32, true);
    image.set(kernel.subarray(offset, offset + size), out + next);
    words(header + 24, [next]);
    words(header + 8, [view.getUint32(header + 8, true) | 2]);
    next += (size + 7) & ~7;
  }
  if (out + next !== image.length) throw Error('Bad ELF metadata layout');
  return image.buffer;
}
