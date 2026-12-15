// Load only the six authorised reference solutions at the private pilot revision.
// Nothing gets written into the checkout or returned in the benchmark results.
const {execFileSync} = require('node:child_process');
const assert = require('node:assert/strict');
const revision = 'f2298336513007893a62746c25871af55816d7cd';
module.exports = directory => {
  const read = file => execFileSync('git',['-C',directory,'show',revision+':'+file],
    {encoding:'utf8',maxBuffer:16*1024*1024});
  const lessons = JSON.parse(read('dist/lessons.js').split('window.LESSONS = ')[1].split('\n];')[0]+']');
  const exercises = JSON.parse(read('native/exercises/tests.json'));
  const course = JSON.parse(read('native/course.json'));
  const names = course.chapters.filter(c=>c.part===0).flatMap(c=>{
    assert.match(c.workspace, /^native\/chapters\/[a-z-]+$/);
    return [...read(c.workspace+'/README.md').matchAll(/^make exercise EXERCISE=([\w-]+)$/gm)].map(m=>m[1]);
  });
  assert.equal(new Set(names).size,6);
  const cases=names.map(name=>({name, solution:lessons.find(x=>x.id===name).solution,
    expected:exercises[name].map(test=>'PASS '+test.name)}));
  assert.equal(cases.flatMap(x=>x.expected).length,24);
  return cases;
};
