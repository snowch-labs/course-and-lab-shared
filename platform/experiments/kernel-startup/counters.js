// SPDX-License-Identifier: MIT
// Inserted in a private loader. Report only numeric counters, never serial text.
function observe(vm, stat) {
    const samples = new Set();
    const fields = [0, 1, 4, 5, 7, 8, 9, 11, 12, 13, 16, 30, 33, 34, 35];
    function sample(name) {
        if (samples.has(name)) return;
        samples.add(name);
        const values = fields.map(id => stat(0, id));
        console.debug('TIER', name, Math.round(performance.now()), ...values);
    }
    let line = '';
    vm.add_listener('serial0-output-byte', n => {
        if (n === 10) {
            if (line.includes('early console in setup')) sample('setup');
            if (line.includes('Linux version ')) sample('kernel');
            if (line.includes('v64-init: loading')) sample('init');
            if (line.includes('v64-init: handing off')) sample('handoff');
            if (line.trim() === 'Hello, C!') sample('program');
            line = '';
        } else {
            line = (line + String.fromCharCode(n)).slice(-512);
            if (line.endsWith('# ')) sample('prompt');
        }
    });
}
