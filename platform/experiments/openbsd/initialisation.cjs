// Fixed commands only. Use the audited direct CD and a new VM for each plan.
const version = tool => ['first', 'repeat'].map(pass =>
  [tool + '-' + pass, tool + ' --version', null, tool === 'cc' ? 'OpenBSD clang version 22.1.6' : 'LLD']);

// A diagnostic for this exact object and cc driver only. Verify the printed
// link recipe before calling ld. Never evaluate a command from the terminal.
const inputs = '/usr/lib/crt0.o /usr/lib/crtbegin.o -L/usr/lib hello.o ' +
  '-lcompiler_rt -lc -lcompiler_rt /usr/lib/crtend.o';
const link = '/usr/bin/ld -e __start --eh-frame-hdr -dynamic-linker /usr/libexec/ld.so -o linked ' + inputs;
const driver = 'cc hello.o -o linked';
const run = ' && ./linked';
const output = 'Hello, C!';
const pair = (label, a, b, expected = output) => [
  [label + '-a1', a + run, expected], [label + '-b1', b + run, expected],
  [label + '-b2', b + run, expected], [label + '-a2', a + run, expected],
];

module.exports = {
  'cc-first': [...version('cc'), ...version('ld')],
  'ld-first': [...version('ld'), ...version('cc')],

  'loader-trace': [
    ['map-cc', 'LD_TRACE_LOADED_OBJECTS=1 cc --version', null, 'libc++.so.13.0'],
    ['map-ld', 'LD_TRACE_LOADED_OBJECTS=1 ld --version', null, 'libc++.so.13.0'],
    ...version('cc'), ...version('ld'),
  ],
  'clang-phases': [
    ['driver', 'cc -### hello.c -o plan 2>plan.txt'],
    ['preprocess', 'cc -E hello.c -o hello.i'],
    ['syntax', 'cc -fsyntax-only hello.c'],
    ['assembly', 'cc -S hello.c -o hello.s'],
    ['object', 'cc -c hello.c -o hello.o'],
    ['link', 'cc hello.o -o linked'],
    ['execute', './linked', 'Hello, C!'],
  ],
  'link-driver': [
    ['object', 'cc -c hello.c -o hello.o'],
    ['recipe', 'cc -### hello.o -o linked 2>&1', null, link.split(' ').map(x => '"' + x + '"').join(' ')],
    ['cold-link', driver + run, output],
    ...pair('link', driver, link),
  ],
  'frontend': [
    ['cold-build', 'cc hello.c -o linked' + run, output],
    ...pair('frontend', 'cc -fintegrated-cc1 hello.c -o linked', 'cc -fno-integrated-cc1 hello.c -o linked'),
  ],
};

// Compare actions that preserve the native driver and its default libraries.
const main = [
  ['header', "echo '#include <stdio.h>' > main.c"],
  ['main', `echo 'int value(void); int main(void){printf("%d%c",value(),10);}' >> main.c`],
];
const edit = n => ['edit-' + n, "echo 'int value(void){return " + n + ";}' > value.c"];
const two = 'cc main.c value.c -o linked';
const rebuild = 'cc -c value.c && cc main.o value.o -o linked';
const combined = 'cc main.o value.c -o linked';

module.exports.precheck = [
  ['invalid', "echo 'int main(void){return missing;}' > bad.c"],
  ['diagnostic', 'cc bad.c -o fail', null, "undeclared identifier 'missing'", 1],
  ['syntax-error', 'cc -fsyntax-only bad.c', null, "undeclared identifier 'missing'", 1],
  ['valid-build', 'cc hello.c -o linked' + run, output],
  ...pair('precheck', 'cc -fsyntax-only hello.c && cc hello.c -o linked', 'cc hello.c -o linked'),
];

module.exports.batch = [
  ...main, edit(21),
  ['original', two + run, '21'],
  ...pair('batch', 'cc -c main.c && cc -c value.c && cc main.o value.o -o linked',
    'cc -c main.c value.c && cc main.o value.o -o linked', '21'),
];

module.exports.edit = [
  ...main, edit(21),
  ['objects', 'cc -c main.c && ' + rebuild + run, '21'],
  edit(42), ['full', two + run, '42'],
  edit(63), ['separate', rebuild + run, '63'],
  edit(84), ['combined', combined + run, '84'],
  edit(105), ['combined-again', combined + run, '105'],
  edit(126), ['separate-again', rebuild + run, '126'],
  edit(147), ['full-again', two + run, '147'],
];

module.exports.validation = [
  ...main, edit(21),
  ['initial', 'cc -c main.c && ' + rebuild + run, '21'],
];
let value = 21;
for (let i = 1; i <= 5; i++) {
  for (const arm of (i % 2 ? 'ab' : 'ba')) {
    module.exports.validation.push(edit(++value),
      ['edit-' + arm + i, (arm === 'a' ? rebuild : combined) + run, String(value)]);
  }
}
module.exports.validation.push(
  ['broken', "echo 'int value(void){return missing;}' > value.c"],
  ['reject', combined, null, "undeclared identifier 'missing'", 1],
  edit(88), ['repaired', combined + run, '88'],
);

// Diagnostic output comes from the guest's own ld.so on the serial port.
module.exports.loader = ['cc', 'ld'].flatMap(tool =>
  ['first', 'repeat', 'now', 'now-again', 'default'].map(pass => [
    tool + '-' + pass, 'LD_DEBUG=1 ' + (pass.startsWith('now') ? 'LD_BIND_NOW=1 ' : '') +
      tool + ' --version', null, tool === 'cc' ? 'OpenBSD clang version 22.1.6' : 'LLD',
  ]));
