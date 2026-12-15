// All instance material stays inside this disposable browser context.
const {chromium} = require('playwright');
const config = require('../cold/config.cjs');
const machines = require('../cold/machines.cjs');
const fs = require('node:fs');
const {join} = require('node:path');

function install({source,invalid}) {
  const expected = new Map(), seen = new Set();
  async function sync(execute,id) {
    const before = Number(await execute('date +%s'));
    const lag = Math.floor(Date.now()/1000)-before;
    const iso = new Date().toISOString().slice(0,19).replace('T',' ');
    const corrected = Number(await execute("busybox date -u -s '"+iso+"' >/dev/null && date +%s"));
    const error = Math.abs(Math.floor(Date.now()/1000)-corrected);
    if (!Number.isSafeInteger(lag) || !Number.isSafeInteger(error) || error>2)
      throw Error('Clock outside tolerance');
    await window.observe({machineId:id,stage:'clock',lag,error});
  }
  window.prepareGuest = async (vm,execute,id) => {
    const bytes = crypto.getRandomValues(new Uint8Array(80));
    const machine = Array.from(bytes.slice(64),v=>v.toString(16).padStart(2,'0')).join('');
    expected.set(id,machine);
    await vm.create_file('/guest.py',new TextEncoder().encode(source));
    if (invalid) bytes.fill(0);
    try {
      await vm.create_file('/seed',bytes);
      if (await execute('python3 -I -S /mnt/host/guest.py') !== 'prepared')
        throw Error('Provisioning rejected');
    } finally { bytes.fill(0); }
    await window.observe({machineId:id,stage:'reseeded'});
    await window.checkGuest({execute,id});
    const sample = await execute('head -c 32 /dev/urandom | sha256sum');
    const boot = await execute('cat /proc/sys/kernel/random/boot_id');
    if (!/^[0-9a-f]{64} /.test(sample) || !/^[0-9a-f-]{36}$/.test(boot) ||
        [sample,boot,machine].some(x=>seen.has(x))) throw Error('Invalid or repeated identity');
    for (const x of [sample,boot,machine]) seen.add(x);
    await window.observe({machineId:id,stage:'identity-checked'});
    await sync(execute,id);
  };
  window.checkGuest = async ({execute,id})=>{
    const machine = expected.get(id);
    const observed = await execute('test ! -e /mnt/host/seed && cat /etc/machine-id /proc/sys/kernel/hostname');
    if (observed !== machine+'\nlab-'+machine.slice(0,16)) throw Error('Instance mismatch');
  };
  window.checkResume = execute => sync(execute,1);
}

async function main(dir,invalid) {
  const start = Date.now();
  const browser = await chromium.launch({executablePath:config.executablePath});
  const events = [];
  const timer = setTimeout(()=>browser.close(),180000);
  try {
    const donor = config.donor(join(dir,'donor1.json'),browser.version());
    const page = await browser.newPage({serviceWorkers:'block'});
    await page.exposeFunction('observe',event=>{ events.push({...event,ms:Date.now()-start}); console.error(event.stage,Date.now()-start); });
    await page.goto(config.url);
    const origin = await page.evaluate(()=>performance.timeOrigin);
    await page.evaluate(install,{source:fs.readFileSync(join(__dirname,'guest.py'),'utf8'),invalid});
    const result = await page.evaluate(machines,{origin,donor,pin:config.pin,count:2,
      strategy:'sequential',shared:false,validation:false,framed:true,gated:true});
    if (invalid || result.duplicateIds || result.duplicateRandom) throw Error('Safety test failed');
    console.log(JSON.stringify({events,requests:result.requests,bytes:result.bytes}));
  } catch (e) {
    console.log(JSON.stringify({events,failure:e.message.split('\n')[0].slice(0,90)}));
    if (!invalid || !e.message.includes('Agent operation failed 21') ||
        events.some(x=>x.stage==='shell-ready')) process.exitCode=1;
  } finally { clearTimeout(timer); await browser.close(); }
}
main(process.argv[2],process.argv[3]==='invalid');
