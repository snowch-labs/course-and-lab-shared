// SPDX-License-Identifier: MIT
// The smallest page with a program of several files: a plain textarea as the editor,
// the tabs above it, and the one text that a course saves and checks.
import {programFiles, C_FILES} from './program-files.mjs';
import {mountFileTabs} from './file-tabs.mjs';

const c = programFiles(C_FILES), code = document.querySelector('#code');
let files = c.split(`#file main.c
#include <stdio.h>
#include "count.h"

int main(void) {
  printf("%d\\n", count("hello"));
  return 0;
}
#file count.h
int count(const char *text);
#file count.c
#include "count.h"

int count(const char *text) {
  int n = 0;
  while (text[n]) n++;
  return n;
}`);
const chosen = [];
const tabs = mountFileTabs(document.querySelector('#editor'), {
  onChoose({index, name, previous}) {
    chosen.push({index, name, previous});
    files.find(file => file.name === previous).text = code.value;
    code.value = files.find(file => file.name === name).text;
  },
});
const whole = () => { files.find(file => file.name === tabs.name).text = code.value; return c.join(files); };
tabs.show(files.map(({name}) => name));
code.value = files[0].text;

// For the tests.
globalThis.lesson = {
  tabs, whole, chosen,
  load(source) { files = c.split(source); tabs.show(files?.map(({name}) => name)); code.value = files ? files[tabs.index].text : source; },
};
