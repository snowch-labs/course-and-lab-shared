// All instance material stays inside this disposable browser context.
const {chromium} = require('playwright');
const config = require('../cold/config.cjs');
const machines = require('../cold/machines.cjs');
const fs = require('node:fs');
const {join} = require('node:path');

function install({source,invalid,native,replay}) {
  const expected = new Map(), seen = new Set();
  async function sync(vm,execute,id) {
    const before = Number(await execute('date +%s'));
    const lag = Math.floor(Date.now()/1000)-before;
    // Pinned emulator internals. Change calendar offsets only, never the
    // running time used to schedule interrupts or account for CPU progress.
    const {clock,devices:{rtc}} = vm.v86.cpu;
    if (clock.mode !== 'normal' || rtc.next_interrupt_alarm !== 0)
      throw Error('Unsupported clock or pending alarm');
    const time = clock.now();
    rtc.update_time(time);
    const host = Date.now();
    const rtcLagMs = Math.round(host-rtc.rtc_time);
    rtc.rtc_time = host;
    clock.wall_epoch_ms = host-time;
    const iso = new Date().toISOString().slice(0,19).replace('T',' ');
    const corrected = Number(await execute("busybox date -u -s '"+iso+"' >/dev/null && date +%s"));
    const error = Math.abs(Math.floor(Date.now()/1000)-corrected);
    if (!Number.isSafeInteger(lag) || !Number.isSafeInteger(error) || error>2)
      throw Error('Clock outside tolerance');
    const after = clock.now();
    rtc.update_time(after);
    const rtcErrorMs = Math.round(Math.abs(Date.now()-rtc.rtc_time));
    if (!Number.isFinite(rtcLagMs+rtcErrorMs+after) || after<time ||
        rtcErrorMs>2000 || Math.abs(clock.wall_time()-Date.now())>2000)
      throw Error('Calendar outside tolerance');
    await window.observe({machineId:id,stage:'clock',lag,error,rtcLagMs,rtcErrorMs});
  }
  window.prepareGuest = async (vm,execute,id) => {
    const bytes = crypto.getRandomValues(new Uint8Array(80));
    // Fault injection uses the first guest's identifier only. Always obtain
    // independent kernel seed material, even for this rejection probe.
    if (replay && id===2) bytes.set(expected.get(1).match(/../g).map(x=>parseInt(x,16)),64);
    const machine = Array.from(bytes.slice(64),v=>v.toString(16).padStart(2,'0')).join('');
    expected.set(id,machine);
    const helper = native ? Uint8Array.from(atob(source), x=>x.charCodeAt(0)) : new TextEncoder().encode(source);
    await vm.create_file('/guest-helper',helper);
    const command = native
      ? 'cp /mnt/host/guest-helper /tmp/provision && chmod 700 /tmp/provision && /tmp/provision && rm /tmp/provision && echo prepared'
      : 'python3 -I -S /mnt/host/guest-helper';
    if (invalid) bytes.fill(0);
    try {
      await vm.create_file('/seed',bytes);
      if (await execute(command) !== 'prepared')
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
    await sync(vm,execute,id);
  };
  window.checkGuest = async ({execute,id})=>{
    const machine = expected.get(id);
    const observed = await execute('test ! -e /mnt/host/seed && cat /etc/machine-id /proc/sys/kernel/hostname');
    if (observed !== machine+'\nlab-'+machine.slice(0,16)) throw Error('Instance mismatch');
  };
  window.checkResume = (vm,execute) => sync(vm,execute,1);
}

async function main(dir,invalid,replay) {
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
    const native = process.argv.includes('--native');
    const source = native ? fs.readFileSync(join(dir,'seed'),'base64')
                          : fs.readFileSync(join(__dirname,'guest.py'),'utf8');
    if (native && require('node:crypto').createHash('sha256').update(source,'base64').digest('hex') !==
        '9b5f023d1cf398b0b32d7d26eb4e06d9d519fc896f41014e3cd0a318e4f32432')
      throw Error('Unrecognised helper build');
    await page.evaluate(install,{source,invalid,native,replay});
    const result = await page.evaluate(machines,{origin,donor,pin:config.pin,count:2,
      strategy:'sequential',shared:false,validation:false,framed:true,gated:true,compile:process.argv.includes('--compile')});
    if (invalid || replay || result.duplicateIds || result.duplicateRandom) throw Error('Safety test failed');
    console.log(JSON.stringify({events,requests:result.requests,bytes:result.bytes}));
  } catch (e) {
    console.log(JSON.stringify({events,failure:e.message.split('\n')[0].slice(0,90)}));
    const shells = events.filter(x=>x.stage==='shell-ready');
    const rejectedSeed = invalid && e.message.includes('Agent operation failed 21') && !shells.length;
    const rejectedReplay = replay && e.message.includes('Invalid or repeated identity') &&
      shells.length===1 && shells[0].machineId===1 && events.some(x=>x.machineId===2 && x.stage==='reseeded');
    if (!rejectedSeed && !rejectedReplay) process.exitCode=1;
  } finally { clearTimeout(timer); await browser.close(); }
}
main(process.argv[2],process.argv.includes('invalid'),process.argv.includes('replay'));
