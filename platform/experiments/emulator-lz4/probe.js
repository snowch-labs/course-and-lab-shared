// SPDX-License-Identifier: MIT
// Local only. Expose numeric counters without exporting guest memory.
const requested = EXPECTED_SETTINGS;
let ids;
function sample() {
    if (!ids) {
        const table = new Uint8Array(core.memory.buffer, core.jit_switch_text(0), core.jit_switch_text_length(0));
        ids = new TextDecoder().decode(table.slice()).trim().split('\n').map(row => row.split(' ')[0]);
        for (const [key, value] of Object.entries(requested)) {
            const id = ids.indexOf(key);
            if (id < 0 || core.jit_switch_explicit(id) !== value) throw Error('Inactive switch '+key);
        }
    }
    return [0, 5, 7, 8, 9, 11, 16, 30, 33, 34, 35].map(id => core.jit_stat(0, id));
}
vm.measureTier = sample;
