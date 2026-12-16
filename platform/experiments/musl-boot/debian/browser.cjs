// SPDX-License-Identifier: MIT
const {chromium} = require('playwright');
const assert = require('node:assert/strict');

async function exercise(site, profile) {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM});
  try {
    const page = await browser.newPage({serviceWorkers: 'block'});
    page.on('console', m => console.log(profile, m.text()));
    const requests = [];
    page.on('request', r => requests.push(r.url()));
    await page.goto(site);
    await page.evaluate(async profile => {
      const {bootProfile,disk} = await import('./profiles.mjs');
      await new Promise((resolve,reject) => {
        const bad = disk(location.href,'base',{size:262144,parts:['0'.repeat(64)]},
          262144,e => e.message.includes('SHA-256 mismatch') ? resolve() : reject(e));
        bad.get(0,1,() => reject(Error('Accepted corrupt disk')));
      });
      let serial = '', line = '', fatal, prompt = 0, ready = 0, id = 0;
      const replies = [];
      const vm = await bootProfile(profile,'./',e => { fatal = e; });
      vm.add_listener('serial0-output-byte', byte => {
        serial = (serial + String.fromCharCode(byte)).slice(-2000);
        if (serial.endsWith('# ')) prompt++;
      });
      vm.add_listener('serial1-output-byte', byte => {
        if (byte === 10) {
          if (line === 'AGENT-READY') ready++;
          else replies.push(line);
          line = '';
        } else if (byte !== 13) line += String.fromCharCode(byte);
      });
      async function wait(label, test, limit=180000) {
        const start = performance.now();
        for (;;) {
          if (fatal) throw fatal;
          const value = test();
          if (value) return value;
          if (performance.now()-start > limit || serial.includes('v64-init: stopped'))
            throw Error(label+' '+serial+' '+replies.slice(-3).join(' '));
          await new Promise(resolve => setTimeout(resolve,50));
        }
      }
      async function ask(send, prefix) {
        vm.serial_send_bytes(1,new TextEncoder().encode(send+'\n'));
        return wait(prefix,() => replies.find(x => x.startsWith(prefix)));
      }
      async function run(label, script, limit=180) {
        const tag = 'job'+(++id);
        for (const part of btoa('set -eu\ncd /tmp\n'+script).match(/.{1,512}/g)) {
          const ack = await ask('S '+tag+' '+part,'A '+tag);
          replies.splice(replies.indexOf(ack),1);
        }
        const result = await ask('X '+tag+' '+limit,'R '+tag+' ');
        const [, , status, expired, out, err] = result.split(' ');
        if (limit===1 ? expired!=='1' || status==='0' : status!=='0' || expired!=='0')
          throw Error(label+' '+status+' '+expired+' '+atob(out)+' '+atob(err));
        console.log(label+' passed', atob(out).slice(-120));
      }
      try {
        await wait('boot',() => ready && prompt);
        await ask('P hello','P hello');
        await run('guest',`test "$(readlink /proc/1/exe)" = /init
test "$(readlink /bin/sh)" = dash
test ! -e /usr/bin/tini-static
! command -v busybox
test ! -e /bin/busybox
test -f /run/lab/sysinit
test "$(hostname)" = lab
ip link show lo | grep -q UP
unshare --pid --mount --fork --kill-child --mount-proc tini -s -- sh -c 'test "$(cat /proc/1/comm)" = tini'
mkdir src dst
echo test >src/a
sed -i s/test/pass/ src/a
tar -czf lesson.tgz -C src a
tar xzf lesson.tgz -C dst
diff src/a dst/a
awk '{print $1}' dst/a | grep -qx pass
printf hello | base64 -w 0 | base64 -d
cat /run/lab/layers`);
        await run('timeout','sleep 30',1);
        await ask('P recovered','P recovered');
        await run('agent identity','tr "\\000" "\\n" </proc/$PPID/cmdline | grep -Fx /usr/local/sbin/lab-agent\necho "$PPID" >/run/lab/agent/test-pid');
        const previous = prompt;
        vm.serial0_send('exit\n');
        await wait('console respawn',() => prompt > previous);
        vm.serial0_send("echo CON''SOLE_OK\n");
        await wait('console command',() => /\nCONSOLE_OK\r?\n/.test(serial));
        vm.serial0_send("kill -TERM $(cat /run/lab/agent/test-pid)\n");
        await wait('agent respawn',() => ready > 1,30000);
        await ask('P respawned','P respawned');
        console.log('both serial services respawned');
        if (profile === 'base') await run('base isolation','! command -v gcc && test ! -e /dev/sdb');
        else await run('C development',`pkg-config --version
printf '%s\\n' '#include <stdio.h>' 'int main(void){puts("Hello, C!");}' > hello.c
printf 'all:\\n\\tgcc hello.c -o hello\\n' > Makefile
make
./hello >out
grep -Fx 'Hello, C!' out
echo 'int main( {' > bad.c
if gcc bad.c -o bad 2>err; then exit 1; fi
grep -q error err`);
      } finally { vm.destroy(); }
    },profile);
    const count = name => requests.filter(u => u.startsWith(site+name+'/')).length;
    assert(requests.every(u => u.startsWith(site) || u.startsWith('blob:')));
    assert(count('base')>1);
    assert.equal(count('c-dev')>0,profile==='c-dev');
    assert(count('c-dev')<400);
    console.log(profile,'disk requests',count('base'),count('c-dev'));
  } finally { await browser.close(); }
}
(async () => {
  for (const name of ['base','c-dev']) await exercise(process.argv[2],name);
})().catch(e => {console.error(e);process.exitCode=1;});
