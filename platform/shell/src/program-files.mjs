// SPDX-License-Identifier: MIT
// A program of several files, kept as one text. No page code, so tests and checks can use it.
//
// Lessons, saved work, hints and the checks all keep a program as one text. A program of
// several files is that text with a line `#file NAME` before each file:
//
//   #file main.c
//   #include "count.h"
//   ...
//   #file count.h
//   int count(const char *text);
//
// The editor shows each file in a tab of its own (file-tabs.mjs), and the build gets the
// files one by one, from program(). The one text is never built as it is: the `#file` lines
// are not sent to a compiler or an assembler. That is what lets every language use the same
// line. In assembly with `#` comments it is a comment anyway. In C it is not: `#file` would be
// an unknown directive, and the files could not be joined into one translation unit either.
// So the one text is only for keeping and reading the program: saved work, the lesson's own
// program, and checks and hints that look for words in it (a hint can name a file, as in
// /#file count\.h[^]*int count/).
//
// Which names a file may have is the course's setting, so each language keeps its rules:
//
//   const files = programFiles(C_FILES);          // .c and .h
//   const files = programFiles(ASSEMBLY_FILES);   // .s, and at most one .ld
//
// A text whose first line is not a `#file` line is one plain program, as before.

// A line that starts a file. The name is checked apart, so a wrong name gets words, not a build error.
const HEAD = /^#file +(.*?) *\r?$/;
// The words of a count, for the note under the tabs and for messages.
const COUNT = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'];
export const count = number => COUNT[number] ?? String(number);

// The settings of two languages. `extensions` are the endings a name may have. `once` are the
// endings that at most one file may have. `most` is the largest number of files.
export const C_FILES = Object.freeze({extensions: Object.freeze(['c', 'h'])});
export const ASSEMBLY_FILES = Object.freeze({extensions: Object.freeze(['s', 'ld']), once: Object.freeze(['ld'])});

// Words for a place: "line 4 of `main.c`", or "line 4" in a program of one file.
export const where = (line, file) => file ? `line ${line} of \`${file}\`` : `line ${line}`;

export function programFiles({extensions, once = [], most = 6} = {}) {
  if (!extensions?.length || extensions.some(ending => !/^[a-z0-9]{1,8}$/.test(ending)))
    throw new TypeError('programFiles needs extensions, such as ["c", "h"]');
  const NAME = new RegExp(`^[A-Za-z_][\\w-]{0,40}\\.(${extensions.join('|')})$`);
  const endings = extensions.map(ending => '.' + ending).join(' or ').replace(/ or (?=.* or )/g, ', ');

  // Whether a name is allowed. A name starts with a letter or _, and has no spaces or folders.
  const isName = name => NAME.test(name);

  // The files of a text, as [{name, text}], or null when it is one plain program.
  function split(source) {
    const lines = String(source).split('\n');
    if (!HEAD.test(lines[0])) return null;
    const files = [];
    for (const line of lines) {
      const head = HEAD.exec(line);
      if (head) files.push({name: head[1], lines: []});
      else files.at(-1).lines.push(line);
    }
    return files.map(({name, lines}) => ({name, text: lines.join('\n')}));
  }
  // The one text of several files. split(join(files)) gives the same files back.
  const join = files => files.map(({name, text}) => `#file ${name}\n${text}`).join('\n');
  // What the build gets: {files: [{name, text}]} for several files, {source} for one.
  // Check problems() first: the build should not see a file with a wrong name.
  const program = source => { const files = split(source); return files ? {files} : {source}; };

  // The name of the file and the line in it, for a line of the one text (from 1).
  // Line 0, "no line", stays 0. The `#file` line itself is line 0 of its file.
  function place(source, line) {
    const files = split(source);
    if (!files || !line) return {file: files?.[0]?.name, line};
    let at = line;
    for (const {name, text} of files) {
      at--;                                       // the #file line
      const lines = text.split('\n').length;
      if (at <= lines) return {file: name, line: Math.max(at, 0)};
      at -= lines;
    }
    return {file: files.at(-1).name, line: 0};
  }
  // A line of a file as a line of the one text. A file that is not there gives 0.
  function lineOf(source, file, line) {
    const files = split(source);
    if (!files || !line) return line;
    let at = 0;
    for (const {name, text} of files) {
      at++;
      if (name === file) return at + line;
      at += text.split('\n').length;
    }
    return 0;
  }

  // What is wrong with the files, in words for the learner; an empty list when nothing is.
  // Takes the one text or the list of files. A course checks this before it saves or builds.
  function problems(source) {
    const files = typeof source === 'string' ? split(source) : source;
    if (!files) return [];
    const found = [], seen = new Set();
    if (files.length > most) found.push(`A program here has at most ${count(most)} files. This one has ${files.length}.`);
    for (const {name, text} of files) {
      if (!isName(name)) found.push(`\`${name || '(no name)'}\` cannot be the name of a file here. A name starts with a letter, has no spaces and ends in ${endings}.`);
      else if (seen.has(name)) found.push(`Two files are named \`${name}\`. Each file needs a name of its own.`);
      seen.add(name);
      const line = text.split('\n').findIndex(row => HEAD.test(row));
      if (line >= 0) found.push(`Line ${line + 1} of \`${name}\` starts with \`#file\`. That line would start a new file, so change it.`);
    }
    for (const ending of once) {
      const named = files.filter(({name}) => name.endsWith('.' + ending));
      if (named.length > 1) found.push(`Only one file may end in .${ending}. Here ${count(named.length)} do.`);
    }
    return found;
  }

  return Object.freeze({isName, split, join, program, place, lineOf, problems, where});
}
