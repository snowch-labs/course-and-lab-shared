// The caller supplies a verified asset reader. A prepared state belongs to
// one machine and one session. Its digest comes from the trusted preparer.
export async function bootInputs(read, digest) {
  if (digest === undefined) {
    const [bzimage, initrd] = await Promise.all([read('/linux.bin'), read('/boot.cpio')]);
    return {
      bzimage, initrd,
      cmdline: 'console=ttyS0 rdinit=/init tsc=reliable mitigations=off random.trust_cpu=on loglevel=5',
    };
  }
  if (!/^[0-9a-f]{64}$/.test(digest)) throw Error('Invalid boot digest');
  const {buffer} = await read('/boot.gz');
  const hash = await crypto.subtle.digest('SHA-256', buffer);
  const hex = Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, '0')).join('');
  if (hex !== digest) throw Error('Boot snapshot changed in transit');
  const stream = new Blob([buffer]).stream().pipeThrough(new DecompressionStream('gzip'));
  return {initial_state: {buffer: await new Response(stream).arrayBuffer()}};
}
