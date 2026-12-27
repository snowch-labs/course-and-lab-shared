// SPDX-License-Identifier: MIT
import test from 'node:test';
import assert from 'node:assert/strict';
import {programFiles, C_FILES, ASSEMBLY_FILES, where, count} from '../src/program-files.mjs';

const c = programFiles(C_FILES), asm = programFiles(ASSEMBLY_FILES);
const files = [
  {name: 'main.c', text: '#include <stdio.h>\n#include "count.h"\n\nint main(void) {\n  return count("hi");\n}'},
  {name: 'count.h', text: 'int count(const char *text);'},
  {name: 'count.c', text: '#include "count.h"\n\nint count(const char *text) { return 2; }\n'},
];
const source = c.join(files);
// Names and texts only, without the count of lines that split() adds.
const plain = list => list.map(({name, text}) => ({name, text}));

test('split and join give the same files back', () => {
  assert.equal(source.split('\n')[0], '#file main.c');
  assert.deepEqual(plain(c.split(source)), files);
  assert.deepEqual(c.split(source).map(({lines}) => lines), [6, 1, 4]);
  assert.equal(c.join(c.split(source)), source);
  // An empty file, and a file that ends in empty lines, keep their text.
  const edges = [{name: 'a.c', text: ''}, {name: 'b.h', text: '\n\n'}, {name: 'c.c', text: 'x'}];
  assert.deepEqual(plain(c.split(c.join(edges))), edges);
  assert.deepEqual(c.split(c.join(edges)).map(({lines}) => lines), [1, 3, 1]);
});

test('a text without a #file line first is one plain program', () => {
  assert.equal(c.split('int main(void) { return 0; }'), null);
  assert.equal(c.split('\n#file main.c\n'), null, 'the #file line must be the first');
  assert.deepEqual(c.program('int x;'), {source: 'int x;'});
  assert.deepEqual(c.program(source), {files: files.map(({name, text}) => ({name, text: text.endsWith('\n') ? text : text + '\n'}))},
    'the build gets the files without their #file lines, each ending in a line break');
  assert.ok(c.program(source).files.every(({text}) => !text.includes('#file')));
});

test('place and lineOf turn a line of the one text into a line of a file, and back', () => {
  // Line 1 is "#file main.c", lines 2 to 7 are main.c, line 8 "#file count.h", line 9 count.h.
  assert.deepEqual(c.place(source, 2), {file: 'main.c', line: 1});
  assert.deepEqual(c.place(source, 7), {file: 'main.c', line: 6});
  assert.deepEqual(c.place(source, 9), {file: 'count.h', line: 1});
  assert.deepEqual(c.place(source, 11), {file: 'count.c', line: 1});
  for (const [file, line] of [['main.c', 1], ['main.c', 6], ['count.h', 1], ['count.c', 3]])
    assert.deepEqual(c.place(source, c.lineOf(source, file, line)), {file, line}, `${file}:${line}`);
  assert.deepEqual(c.place(source, 8), {file: 'count.h', line: 0}, 'the #file line is line 0 of its file');
  assert.deepEqual(c.place(source, 99), {file: 'count.c', line: 0}, 'past the end');
  assert.equal(c.lineOf(source, 'other.c', 3), 0, 'a file that is not there');
});

test('line 0 means no line, and stays 0', () => {
  assert.deepEqual(c.place(source, 0), {file: 'main.c', line: 0});
  assert.equal(c.lineOf(source, 'count.h', 0), 0);
  assert.deepEqual(c.place('int x;', 3), {file: undefined, line: 3}, 'one plain program');
  assert.equal(c.lineOf('int x;', undefined, 3), 3);
});

test('words for a place', () => {
  assert.equal(where(4, 'main.c'), 'line 4 of `main.c`');
  assert.equal(where(4), 'line 4');
  assert.equal(c.where, where);
  assert.equal(count(2), 'two');
  assert.equal(count(12), '12');
});

test('each language has its own names', () => {
  for (const name of ['main.c', 'count.h', 'list_2.c', '_x.h', 'my-list.c']) assert.ok(c.isName(name), name);
  for (const name of ['main.s', 'main.C', 'main', '.c', '2list.c', 'my list.c', 'dir/main.c', 'main.c.txt', 'main.cpp'])
    assert.ok(!c.isName(name), name);
  for (const name of ['main.s', 'twice.s', 'link.ld']) assert.ok(asm.isName(name), name);
  for (const name of ['main.c', 'main.S', 'main.asm']) assert.ok(!asm.isName(name), name);
  assert.ok(!c.isName('a'.repeat(42) + '.c'), 'at most 41 characters before the ending');
  assert.throws(() => programFiles({}), TypeError);
  assert.throws(() => programFiles({extensions: ['c|.*']}), TypeError);
});

test('problems are said in words', () => {
  assert.deepEqual(c.problems(source), []);
  assert.deepEqual(c.problems('int x;'), [], 'one plain program');
  const wrong = c.problems('#file main.c\nint x;\n#file main.s\n#file main.c\n#file my list.c\n#file \n');
  assert.deepEqual(wrong, [
    '`main.s` cannot be the name of a file here. A name starts with a letter or _, has no spaces and ends in .c or .h.',
    'Two files are named `main.c`. Each file needs a name of its own.',
    '`my list.c` cannot be the name of a file here. A name starts with a letter or _, has no spaces and ends in .c or .h.',
    '`(no name)` cannot be the name of a file here. A name starts with a letter or _, has no spaces and ends in .c or .h.',
  ]);
  // A file that the learner edits in its tab can get a line that would start another file.
  assert.match(c.problems([{name: 'main.c', text: 'int x;\n#file other.c'}])[0], /^Line 2 of `main.c` starts with `#file`/);
  assert.match(asm.problems('#file a.ld\n#file b.ld\n#file main.s\n')[0], /^Only one file may end in \.ld\. Here two do\.$/);
  assert.match(programFiles({extensions: ['s'], most: 2}).problems('#file a.s\n#file b.s\n#file c.s')[0], /at most two files\. This one has 3/);
  assert.match(programFiles({extensions: ['a', 'b', 'c']}).problems('#file x.d\n')[0], /ends in \.a, \.b or \.c\.$/);
});

test('a text from Windows keeps its names', () => {
  assert.deepEqual(c.split('#file main.c\r\nint x;\r'), [{name: 'main.c', text: 'int x;\r', lines: 1}]);
});

test('a file with no line at all keeps its place, and the text comes back as it was', () => {
  const text = '#file a.c\n#file b.c\nx';
  assert.deepEqual(c.split(text), [{name: 'a.c', text: '', lines: 0}, {name: 'b.c', text: 'x', lines: 1}]);
  assert.equal(c.join(c.split(text)), text);
  assert.deepEqual(c.place(text, 1), {file: 'a.c', line: 0});
  assert.deepEqual(c.place(text, 2), {file: 'b.c', line: 0});
  assert.deepEqual(c.place(text, 3), {file: 'b.c', line: 1});
  assert.equal(c.lineOf(text, 'b.c', 1), 3);
  assert.equal(c.lineOf(text, 'a.c', 1), 0, 'a.c has no line 1');
  // One empty line is not the same as no line.
  const empty = '#file a.c\n\n#file b.c\nx';
  assert.deepEqual(c.split(empty)[0], {name: 'a.c', text: '', lines: 1});
  assert.equal(c.join(c.split(empty)), empty);
  assert.deepEqual(c.place(empty, 2), {file: 'a.c', line: 1});
  for (const one of [source, text, empty, '#file a.c\nx\n', '#file a.c\n#file b.c', '#file a.c\n\n\n#file b.h\n'])
    assert.equal(c.join(c.split(one)), one, JSON.stringify(one));
});

test('lines past the end are line 0, not a line of the next file', () => {
  assert.deepEqual(c.place(source, 99), {file: 'count.c', line: 0});
  assert.equal(c.lineOf(source, 'main.c', 7), 0, 'main.c has 6 lines');
  assert.equal(c.lineOf(source, 'count.h', 2), 0);
});

test('the build never gets a file with a wrong name, and each file ends in a line break', () => {
  assert.throws(() => c.program('#file ../../etc/x.c\nint x;'), error => error.problems?.length === 1 && /`..\/..\/etc\/x.c` cannot be the name/.test(error.message));
  assert.throws(() => c.program('#file a.c\n#file a.c\n'), /Two files are named/);
  assert.deepEqual(c.program('#file a.c\nint x;\n#file b.h\n#file c.h'), {files: [
    {name: 'a.c', text: 'int x;\n'}, {name: 'b.h', text: ''}, {name: 'c.h', text: ''}]});
});

test('only the list of files shows a #file line inside a file: check before joining', () => {
  const edited = [{name: 'main.c', text: 'int x;\n#file other.c\nint y;'}];
  assert.match(c.problems(edited)[0], /^Line 2 of `main.c` starts with `#file`/);
  // Joined, that line has already made a file of its own, and its name is right.
  const joined = c.join(edited);
  assert.deepEqual(c.split(joined).map(({name}) => name), ['main.c', 'other.c']);
  assert.deepEqual(c.problems(joined), []);
});

test('a file without a text or a name gets words, not an error', () => {
  assert.deepEqual(c.problems([{name: 'a.c'}]), []);
  assert.match(c.problems([{text: 'x'}])[0], /^`\(no name\)` cannot be the name/);
  assert.equal(c.join([{name: 'a.c'}]), '#file a.c\n');
});
