const {chromium} = require('playwright');
const config = require('./config.cjs');
const fs = require('node:fs');
const machines = require('./machines.cjs');

async function run(count,strategy,shared,validation,framed,fresh) {
  if (!['sequential','staggered','concurrent','cycle'].includes(strategy) ||
      !Number.isInteger(count) || count<1 || count>(strategy==='cycle'?5:4)) throw Error('Invalid case');
  const origin = Date.now();
  const record = {count,strategy,shared,validation,framed,fresh,events:[],peak:0};
  const browser = await chromium.launch({executablePath:config.executablePath});
  let timer,interval;
  try {
    const cdp = await browser.newBrowserCDPSession();
    const page = await browser.newPage({serviceWorkers:'block'});
    record.browser = browser.version();
    const donor = fresh ? null : config.donor(process.env.DONOR,record.browser);
    async function sample() {
      const {processInfo} = await cdp.send('SystemInfo.getProcessInfo');
      let rss=0, cpu=0;
      for (const p of processInfo.filter(p=>p.type==='renderer')) {
        try {
          rss += Number(/VmRSS:\s+(\d+)/.exec(fs.readFileSync('/proc/'+p.id+'/status','utf8'))[1]);
          cpu += p.cpuTime;
        } catch {}
      }
      rss=Math.round(rss/1024);
      record.peak=Math.max(record.peak,rss);
      return {rss,cpu:+cpu.toFixed(3)};
    }
    await page.exposeFunction('observe',async mark=>{
      record.events.push({...mark,...await sample()});
      console.error(strategy,count,mark.machineId,mark.stage,mark.elapsedMs);
    });
    interval=setInterval(()=>sample().catch(()=>{}),250);
    await page.goto(fresh ? config.url.replace(':8422/',':8411/') : config.url);
    const params={origin,donor,pin:config.pin,count,strategy,shared,validation,framed,fresh};
    Object.assign(record,await Promise.race([page.evaluate(machines,params),
      new Promise((_,fail)=>{timer=setTimeout(()=>fail(Error('Fleet timeout')),framed?480000:validation?240000:120000);})]));
  } catch(e) { record.error=e.message.split('\n')[0].slice(0,140); }
  finally {
    clearTimeout(timer);
    clearInterval(interval);
    await browser.close();
    console.log(JSON.stringify(record));
    if (record.error) process.exitCode=1;
  }
}
const [count,strategy,cache,extra] = process.argv.slice(2);
run(+count,strategy,cache==='shared',extra==='validate',extra==='framed' || extra==='fresh',extra==='fresh').catch(e=>{console.error(e);process.exitCode=1;});
