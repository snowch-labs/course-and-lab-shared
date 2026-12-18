// SPDX-License-Identifier: MIT
// Injected into the private course driver. Parse pinned data without executing it.
const raw = fs.readFileSync(process.env.LESSONS);
assert.equal(require('node:crypto').createHash('sha256').update(raw).digest('hex'),
  'e2720a906f33ff8c504626ebc26b74d75bbe99685ccbb1498416e93f804f7815');
const lessons = JSON.parse(raw.toString().split('window.LESSONS = ')[1].split('];\n')[0]+']');
const answers = Object.entries({hello:1,numbers:1,guess:7,functions:6,loops:3,textstats:6})
  .map(([id,count])=>{
    const lesson = lessons.find(x=>x.id===id);
    assert.equal(lesson.tests.length,count);
    assert.equal(typeof lesson.solution,'string');
    return {id,count,solution:lesson.solution};
  });
