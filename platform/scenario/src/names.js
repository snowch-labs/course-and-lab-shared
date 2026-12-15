// Safe, deterministic names for kernel objects (interfaces are limited to 15 characters).
import { createHash } from 'node:crypto';

export const IFNAME_MAX = 15;

function hash4(s) {
  return createHash('sha1').update(s).digest('hex').slice(0, 4);
}

// Returns `prefix + base`, shortened with a 4-hex-digit hash suffix when it would exceed 15 characters.
export function ifName(prefix, base) {
  const full = prefix + base;
  if (full.length <= IFNAME_MAX) return full;
  const keep = IFNAME_MAX - 5; // "-" + 4 hex digits
  return `${full.slice(0, keep)}-${hash4(full)}`;
}

// Tracks assigned interface names and refuses collisions (e.g. two long names truncating alike).
export class NameRegistry {
  constructor() {
    this.used = new Map();
  }
  claim(name, owner) {
    if (name.length > IFNAME_MAX) throw new Error(`internal: interface name '${name}' is longer than ${IFNAME_MAX}`);
    const prior = this.used.get(name);
    if (prior && prior !== owner) {
      throw new Error(`interface name collision: '${name}' wanted by both ${prior} and ${owner}; rename one host or network`);
    }
    this.used.set(name, owner);
    return name;
  }
}
