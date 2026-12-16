const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {chromium} = require('playwright');
const measure = require('./page.cjs');
const config = require('./cold/config.cjs');

async function trial(profile, variant, pair, cache) {
  const mode = {course: ['baseline','extended','courseCandidate'].includes(variant), base: variant === 'base', probeWorker: pair > 1, variant};
  const result = {variant, pair, cache, marks: {}, peak: 0};
  const usage = () => Object.fromEntries(fs.readFileSync('/sys/fs/cgroup/cpu.stat','utf8').trim().split('\n')
    .map(line => line.split(' ')).filter(([k]) => ['usage_usec','throttled_usec'].includes(k)));
  const before = usage();
  const origin = Date.now();
  result.start = new Date(origin).toISOString();
  let context, timer, timeoutHandle;
  try {
    context = await chromium.launchPersistentContext(profile, {
      executablePath: process.env.CHROMIUM || '/usr/bin/chromium', serviceWorkers: 'block',
      args: JSON.parse(process.env.VM_FLAGS || '[]')
    });
    const page = context.pages()[0];
    const browser = context.browser();
    result.browser = browser.version();
    if (variant === 'resume' || variant === 'resumeCourse') {
      mode.donor = config.donor(process.env.DONOR, result.browser);
      result.donor = mode.donor.id;
      if (variant === 'resumeCourse' && process.env.PART1)
        mode.cases = require('./cold/course.cjs')(process.env.PART1);
    }
    if (variant === 'courseCandidate' && process.env.PART1)
      mode.cases = require('./cold/course.cjs')(process.env.PART1);
    if (process.env.DIAGNOSTIC) mode.diagnostic = true;
    if (process.env.NET) {
      const [latency, mbps] = process.env.NET.split(',').map(Number);
      const network = await context.newCDPSession(page);
      await network.send('Network.enable');
      await network.send('Network.emulateNetworkConditions', {offline:false, latency,
        downloadThroughput:mbps*125000, uploadThroughput:mbps*125000});
      result.net = [latency, mbps];
    }
    const cdp = await browser.newBrowserCDPSession();
    async function sample() {
      const {processInfo} = await cdp.send('SystemInfo.getProcessInfo');
      let rss = 0, cpu = 0;
      for (const {type,id,cpuTime} of processInfo) if (type === 'renderer') {
        try {
          rss += +/VmRSS:\s+(\d+)/.exec(fs.readFileSync('/proc/' + id + '/status','utf8'))[1];
          cpu += cpuTime;
        } catch {}
      }
      rss = Math.round(rss/1024);
      result.peak = Math.max(result.peak,rss);
      return {rss, cpu: +cpu.toFixed(2)};
    }
    const pending = [];
    function mark({name,...data}) {
      result.marks[name] = data;
      console.error(variant,pair,cache,name,data.t);
      pending.push(sample().then(x => Object.assign(data,x)).catch(()=>{}));
    }
    mark({name:'launch', t:Date.now()-origin});
    timer = setInterval(()=>sample().catch(()=>{}),1000);
    await page.exposeFunction('report', mark);
    await page.goto(mode.donor ? config.url : process.env.SITE || 'http://127.0.0.1:8411/course/linux/');
    const details = await Promise.race([page.evaluate(measure,{origin, mode, timeout:mode.cases ? 900000 : 480000}),
      new Promise((_,reject)=>{timeoutHandle=setTimeout(()=>reject(Error('Total timeout')),mode.cases ? 2400000 : 1100000);})]);
    Object.assign(result,details);
    await Promise.all(pending);
  } catch(e) {result.error=e.message.slice(0,240);}
  finally {
    clearInterval(timer);
    clearTimeout(timeoutHandle);
    if(context) await context.close();
  }
  const after = usage();
  result.hostCpu = (after.usage_usec-before.usage_usec)/1e6;
  result.throttled = (after.throttled_usec-before.throttled_usec)/1e6;
  console.log(JSON.stringify(result));
  if (result.error) console.error('ERROR', result.error);
}
(async()=>{
  const [variant='baseline', count='5', start='1', caches='cold,warm'] = process.argv.slice(2);
  const variants = ['breakdown','combined','boot','gcc','baseline', 'extended', 'base', 'minimal', 'trace', 'mounts', 'prefetch', 'planned', 'candidate', 'courseCandidate',
    'sync', 'extract', 'early', 'snapshot', 'handoff', 'reuse', 'sparse', 'sparseHandoff', 'resume', 'resumeCourse'];
  if (!variants.includes(variant) || !['cold', 'cold,warm'].includes(caches) ||
      ![count, start].every(v => Number.isSafeInteger(+v) && +v > 0)) {
    throw Error('Expected known variant, positive count and pair number, and cold or cold,warm');
  }
  for(let i=+start; i<+start + Number(count); i++){
    const profile=fs.mkdtempSync(path.join(os.tmpdir(),'v64-prof-'));
    try {
      for(const cache of caches.split(',')) await trial(profile, variant, i, cache);
    } finally { fs.rmSync(profile,{recursive:true,force:true}); }
  }
})();
