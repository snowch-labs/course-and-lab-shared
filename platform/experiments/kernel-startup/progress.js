// SPDX-License-Identifier: MIT
// Read only the pinned local experiment. Do not log memory or addresses.
function progress(vm, expected) {
    let base = null, busy = false;
    const seen = new Set(), previous = new Map();
    const last = 768 * 1024 * 1024 - 0x3f98000;
    function read(address) {
        return vm.read_memory(address, 32);
    }
    async function matches(data, hash) {
        const bytes = new Uint8Array(await crypto.subtle.digest('SHA-256', data));
        return Array.from(bytes, x => x.toString(16).padStart(2, '0')).join('') === hash;
    }
    async function sample() {
        if (busy) return;
        busy = true;
        const start = Math.floor(performance.now());
        try {
            if (base === null) {
                for (let a = 0x1000000; a <= last; a += 0x200000) {
                    const bytes = read(a);
                    if (bytes[0] === 127 && bytes[1] === 69 && bytes[2] === 76 && bytes[3] === 70
                            && await matches(bytes, expected[0][1])) {
                        base = a;
                        break;
                    }
                }
                if (base === null) {
                    previous.set(0, start);
                    return;
                }
            }
            for (const [i, [offset, digest]] of expected.entries()) {
                if (seen.has(i)) continue;
                const data = read(base + offset);
                const end = Math.ceil(performance.now());
                if (await matches(data, digest)) {
                    console.debug('OUTPUT', i, previous.get(i) || 0, end);
                    seen.add(i);
                } else {
                    previous.set(i, start);
                }
            }
            if (seen.size === expected.length) clearInterval(timer);
        } catch {
            clearInterval(timer);
            console.debug('OUTPUT incomplete');
        } finally { busy = false; }
    }
    const timer = setInterval(sample, 25);
    setTimeout(() => clearInterval(timer), 16000);
}
