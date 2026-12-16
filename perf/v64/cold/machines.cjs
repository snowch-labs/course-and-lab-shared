// One browser page, isolated VMs. Return numeric observations only.
module.exports = async function machines({origin, donor, pin, count, strategy, shared, validation, framed, gated = false, compile = false, fresh = false}) {
  const now = () => Math.round(performance.timeOrigin-origin+performance.now());
  const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
  const adapter = await import(fresh ? './profiles.mjs' : shared ? './shared.mjs' : './sparseRestore.mjs');
  const pool = fresh && shared ? adapter.newPool() : undefined;
  let hashes = 0, modules = 0;
  if (fresh) {
    performance.setResourceTimingBufferSize(5000);
    const digest = crypto.subtle.digest.bind(crypto.subtle);
    crypto.subtle.digest = (...args) => { hashes++; return digest(...args); };
    const compileModule = WebAssembly.compile;
    WebAssembly.compile = bytes => {
      if (bytes.byteLength > 1000000) modules++;
      return compileModule(bytes);
    };
  }
  const emit = async (machineId, stage) => window.observe({machineId, stage, elapsedMs:now()});
  let accesses = 0, state, failed, previous = now(), worst = 0;
  const failure = new Promise((_,reject) => failed=reject);
  const tick = setInterval(() => {
    const t = now();
    worst = Math.max(worst, t-previous-50);
    previous = t;
  }, 50);
  const hex = bytes => Array.from(new Uint8Array(bytes), b => b.toString(16).padStart(2,'0')).join('');
  async function verified() {
    accesses++;
    const response = await fetch('./'+donor.id+'.bin', {credentials:'omit', redirect:'error'});
    if (response.status !== 200) throw Error('State unavailable');
    const bytes = await response.arrayBuffer();
    if (bytes.byteLength !== donor.size || hex(await crypto.subtle.digest('SHA-256',bytes)) !== donor.sha)
      throw Error('Invalid state');
    return bytes;
  }
  async function launch(id) {
    const start = now();
    await emit(id,'startup-requested');
    const bytes = fresh ? 'boot' : shared ? (await (state ??= verified())).slice(0) : await verified();
    if (!fresh) await emit(id,'snapshot-verified');
    const vm = await adapter.boot('/v64-0.1.0-rc.2/manifest.json',pin,failed,bytes,pool);
    let line = '', tty = '', serial, reply;
    vm.add_listener('serial0-output-byte', b => {
      tty = (tty + String.fromCharCode(b)).slice(-3000);
      serial?.();
    });
    vm.add_listener('serial1-output-byte', b => {
      if (b === 10) { reply?.(line); line = ''; }
      else if (b !== 13) line += String.fromCharCode(b);
    });
    const ping = () => new Promise(resolve => {
      const start = now();
      reply = text => { if (text === 'P probe'+id) resolve(now()-start); };
      vm.serial_send_bytes(1,new TextEncoder().encode('P probe'+id+'\n'));
    });
    const consoleCommand = cmd => new Promise((resolve,reject) => {
      tty = '';
      serial = () => {
        if (!/\nEND[0-9]+\r?\n/.test(tty)) return;
        serial = null;
        const result = tty.replaceAll('\r','').split('\nBEGIN\n').at(-1).split('\nEND');
        if (result[1]?.trim() !== '0') reject(Error('Guest operation failed for '+id));
        else resolve(result[0].trim());
      };
      vm.serial0_send("echo BE''GIN; ("+cmd+"); rc=$?; echo; echo E''ND$rc\n");
    });
    // Use the existing lab agent for exact payload boundaries on serial1.
    // The interactive serial0 shell still must answer an independent challenge.
    let seq = 0;
    const exchange = (request,prefix) => new Promise(resolve=>{
      reply = text => { if (text.startsWith(prefix)) resolve(text); };
      vm.serial_send_bytes(1,new TextEncoder().encode(request+'\n'));
    });
    async function agentCommand(cmd) {
      const key = 'cycle'+id+'x'+(++seq);
      await exchange('S '+key+' '+btoa(cmd),'A '+key);
      const result = await exchange('X '+key+' 60','R '+key+' ');
      const [, ,code,expired,stdout] = result.split(' ');
      if (code !== '0' || expired !== '0') throw Error('Agent operation failed '+Number(code));
      return atob(stdout).trim();
    }
    const execute = framed ? agentCommand : consoleCommand;
    await new Promise(resolve => vm.add_listener('emulator-started',resolve));
    if (fresh) {
      await emit(id,'emulator-started');
      await new Promise(resolve=>{
        let agent = false, prompt = false;
        const ready = ()=>{
          if (!prompt && /# $/.test(tty)) { prompt = true; void emit(id,'prompt'); }
          if (agent && prompt) resolve();
        };
        reply = text=>{ if (text.includes('AGENT-READY')) { agent=true; void emit(id,'agent-banner'); } ready(); };
        serial = ready;
      });
    } else await emit(id,'snapshot-restored');
    if (fresh) await delay(150);
    const agent = await ping();
    await emit(id,'agent-ready');
    if (gated) await window.prepareGuest(vm,agentCommand,id);
    if (framed) {
      await new Promise(resolve=>{
        tty = '';
        serial = () => {
          if (tty.replaceAll('\r','').includes('\nREADY'+id+'\n')) {
            serial = null;
            resolve();
          }
        };
        vm.serial0_send("echo REA''DY"+id+'\n');
      });
    } else if (await execute('echo ok') !== 'ok') throw Error('Serial echo failed');
    const ready = now();
    await emit(id,'shell-ready');
    if (gated && compile && id===1) {
      const build = "cd /tmp && echo '#include <stdio.h>' >test.c && echo 'int main(void){puts(\"Hello, C!\");}' >>test.c && gcc test.c -o hello && ./hello";
      for (const stage of ['first','repeat']) {
        if (await execute(build)!=='Hello, C!') throw Error('Unexpected program output');
        await emit(id,stage);
      }
    }
    return {id,vm,execute,ping,start,agent,ready};
  }
  async function inspect(g) {
    await g.vm.create_file('/probe',new TextEncoder().encode('guest'+g.id));
    const ans = await g.execute('test ! -e /tmp/probe && echo '+g.id+' >/tmp/probe && uname -m && cat /proc/sys/kernel/random/boot_id && head -c 32 /dev/urandom | sha256sum && date +%s');
    const [arch,identity,random,clock] = ans.split('\n');
    if (arch!=='x86_64' || !identity || !random || !Number(clock)) throw Error('Guest probe failed');
    return {identity,random,clock:Number(clock)};
  }
  async function run() {
    const guests = [], activity = [], records = [];
    let duplicateIds = false, duplicateRandom = false, clockError = 0, correctedClockError;
    const ids = new Set(), samples = new Set();
    async function use(list) {
      const observations = await Promise.all(list.map(inspect));
      for (const {identity,random,clock} of observations) {
        duplicateIds ||= ids.has(identity);
        duplicateRandom ||= samples.has(random);
        ids.add(identity);
        samples.add(random);
        clockError = Math.max(clockError, Math.abs(Math.floor(Date.now()/1000)-clock));
      }
      await Promise.all(list.map(async g => {
        const read = () => g.execute('cat /tmp/probe /mnt/host/probe');
        if (await read() !== g.id+'\nguest'+g.id) throw Error('State leaked');
        const start = now();
        await g.execute('true');
        records.push({id:g.id,start:g.start,ready:g.ready,agentMs:g.agent,echoMs:now()-start});
      }));
    }
    async function stop(g) {
      await emit(g.id,'environment-stopping');
      await g.vm.stop();
      await g.vm.destroy();
      await emit(g.id,'environment-stopped');
    }
    if (strategy==='cycle') {
      for (let id=1;id<=count;id++) {
        const g=await launch(id);
        await use([g]);
        if (fresh) {
          await window.observe({machineId:id,stage:'boot-use',parts:g.vm.readStats(),elapsedMs:now()});
          if (id===1) {
            if (await g.execute("python3 -I -S -c 'print(6*7)'")!=='42') throw Error('Python failed');
            await window.observe({machineId:id,stage:'python-use',parts:g.vm.readStats(),elapsedMs:now()});
            const cmd = "cd /tmp && echo 'int main( {' >broken.c && ! gcc -c broken.c 2>bad && grep -q error bad && echo 'int main(void){return 0;}' >broken.c && gcc broken.c -o fixed && ./fixed && clang broken.c -o again && ./again && pkg-config --version >/dev/null && echo recovered";
            if (await g.execute(cmd)!=='recovered') throw Error('Diagnostics failed');
            await emit(id,'recovered');
          } else if (await g.execute('test ! -e /tmp/broken.c && test ! -e /tmp/fixed && echo clean')!=='clean') {
            throw Error('Reset leaked files');
          } else await emit(id,'clean');
        }
        await stop(g);
        await delay(600);
      }
    } else {
      if (strategy==='concurrent' || strategy==='staggered') {
        guests.push(...await Promise.all(Array.from({length:count},async (_,i)=>{
          if (strategy==='staggered' && i) await delay(i*750);
          return launch(i+1);
        })));
      } else {
        for (let id=1;id<=count;id++) {
          const next = launch(id);
          if (guests.length) {
            await delay(100);
            activity.push(await guests[0].ping());
          }
          guests.push(await next);
        }
      }
      await use(guests);
      if (gated) {
        const g = guests[0];
        await g.vm.stop();
        await delay(4500);
        await g.vm.run();
        await g.ping();
        await window.checkResume(g.vm,g.execute);
        await Promise.all(guests.map(window.checkGuest));
      }
      if (validation) {
        const g = guests[0];
        const begin = now();
        const iso = new Date().toISOString().slice(0,19).replace('T',' ');
        const updated = await g.execute("busybox date -u -s '"+iso+"' >/dev/null && date +%s");
        if (!Number(updated)) throw Error('Clock correction failed');
        correctedClockError = Math.abs(Math.floor(Date.now()/1000)-Number(updated));
        await emit(g.id,'clock-updated');
        const script = "cd /tmp && echo 'int main( {' >bad.c && ! gcc -c bad.c 2>err && grep -q error err && echo 'int main(void){return 0;}' >bad.c && gcc bad.c -o fixed && ./fixed && clang bad.c -o fixed2 && ./fixed2 && make --version >/dev/null && pkg-config --version >/dev/null && rm bad.c fixed fixed2 && echo recovered";
        if (await g.execute(script) !== 'recovered') throw Error('Toolchain regression');
        await emit(g.id,'recovered');
        const python = "python3 -c 'print(6*7)'";
        for (let n=0;n<2;n++) {
          if (await g.execute(python) !== '42') throw Error('Python failure');
          await emit(g.id,'python'+n);
        }
        await g.vm.stop();
        await emit(g.id,'suspended');
        await delay(3000);
        await emit(g.id,'suspend-end');
        await g.vm.run();
        await g.ping();
        await emit(g.id,'resumed');
        if (now() <= begin) throw Error('Clock failure');
      }
      await emit(0,'idle');
      await delay(2000);
      await emit(0,'idle-end');
      if (validation) {
        await delay(8000);
        await emit(0,'late-idle');
        await delay(3000);
        await emit(0,'late-idle-end');
        await guests[0].ping();
      }
      while (guests.length) {
        await stop(guests.pop());
        await delay(500);
        if (guests.length) await guests[0].ping();
      }
    }
    state = undefined;
    await delay(1500);
    await emit(0,'settled');
    const files=performance.getEntriesByType('resource');
    const disks = files.filter(x=>/\/(base|c-dev)\/\d+\.bin$/.test(x.name));
    if (fresh && (duplicateIds || duplicateRandom)) throw Error('Duplicate guest probe');
    return {freshStats:fresh ? {hashes,modules,reads:disks.length,unique:new Set(disks.map(x=>x.name)).size,
      transfers:disks.filter(x=>x.transferSize).length} : undefined, records,duplicateIds,duplicateRandom,clockError,correctedClockError,activity,worst,accesses,
      counts:adapter.counts, requests:files.length,
      bytes:files.reduce((n,x)=>n+(x.transferSize ? x.encodedBodySize:0),0)};
  }
  try { return await Promise.race([run(),failure]); }
  finally { clearInterval(tick); }
};
