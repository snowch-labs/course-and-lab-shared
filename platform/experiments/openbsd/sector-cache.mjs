// Optional per-guest cache over the existing verified, immutable read API.
// Keep at most 4 MiB of completed chunks. Never satisfy a read from a
// partial, failed or in-flight fetch. Callers get their own copy.
export function sectorReader(get, size, chunk) {
  const recent = new Map();
  const limit = Math.floor(4 * 1024 * 1024 / chunk);
  return (offset, length, done) => {
    const start = Math.floor(offset / chunk) * chunk;
    const span = Math.min(chunk, size - start);
    if (!Number.isSafeInteger(offset) || offset < 0 || !Number.isSafeInteger(length) ||
        length <= 0 || offset + length > start + span)
      return get(offset, length, done);
    const copy = part => done(part.slice(offset - start, offset - start + length));
    if (recent.has(start)) return copy(recent.get(start));
    get(start, span, part => {
      if (!recent.has(start) && recent.size >= limit) recent.delete(recent.keys().next().value);
      recent.set(start, part);
      copy(part);
    });
  };
}
