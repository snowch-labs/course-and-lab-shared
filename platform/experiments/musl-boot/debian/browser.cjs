// SPDX-License-Identifier: MIT
const {chromium} = require('playwright');
const assert = require('node:assert/strict');

function fixture(kind) {
  return require('node:child_process').execFileSync('python3',
    ['-B',require('node:path').join(__dirname,'ux/course.py'),kind]).toString('base64');
}

async function exercise(site, profile) {
  const browser = await chromium.launch({executablePath: process.env.CHROMIUM});
  try {
    const page = await browser.newPage({serviceWorkers: 'block'});
    page.on('console', m => console.log(profile, m.text()));
    const requests = [];
    page.on('request', r => requests.push(r.url()));
    await page.goto(site);
    await page.evaluate(async ({profile,support,course}) => {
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
        async function typing(keys,pattern) {
          serial='';
          vm.serial0_send(keys+'\n');
          await wait('console edit',()=>pattern.test(serial) && serial.endsWith('# '),15000);
        }
        await typing('test -n "$BASH_VERSION" && test -z "$HISTFILE" && echo BA'+"''"+'SH_OK',/\nBASH_OK\r?\n/);
        await typing('echo ABX\x7fC',/\nABC\r?\n/);
        await typing('echo AC\x1b[DB',/\nABC\r?\n/);
        await typing('\x1b[A',/\nABC\r?\n/);
        await typing('cd /tmp && touch uniqueFile123 && pwd',/\n\/tmp\r?\nroot@lab:\/tmp# /);
        await typing('echo uniqueFi\t',/\nuniqueFile123 *\r?\n/);
        serial='';
        vm.serial0_send('sleep 15\n');
        await wait('sleep input',()=>serial.includes('sleep 15'),5000);
        await new Promise(resolve=>setTimeout(resolve,500));
        vm.serial0_send('\x03');
        await wait('Ctrl+C',()=>serial.endsWith('# '),5000);
        await typing('echo RE'+"''"+'COVERED',/\nRECOVERED\r?\n/);
        console.log('line editing, history, completion, cwd, Ctrl+C and recovery passed');
        await run('guest',`test "$(readlink /proc/1/exe)" = /init
test "$(readlink /bin/sh)" = dash
test ! -e /usr/bin/tini-static
if command -v busybox; then exit 1; fi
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
        else {
          await vm.create_file('/support.tar',Uint8Array.from(atob(support),x=>x.charCodeAt(0)));
          await vm.create_file('/course.tgz',Uint8Array.from(atob(course),x=>x.charCodeAt(0)));
          await run('9p course, Python, archives and libraries',`test -r /mnt/host/support.tar
tar xf /mnt/host/support.tar
chmod 755 setup.sh
sh setup.sh
cd work
python3 -S -c 'import pathlib; assert pathlib.Path("main.c").is_file()'
test -f /tmp/starter/count.c
export PKG_CONFIG_PATH="$PWD"
test "$(pkg-config --modversion count)" = 1.0
make
test "$(./static-client)" = 42
test "$(LD_LIBRARY_PATH=. ./shared-client)" = 42
cc -std=c11 -O2 -Wall -Wextra -Werror -pthread main.c src/count.c -o native
test "$(./native)" = 42
if command -v perf; then echo 'perf installed'; else echo 'perf absent'; fi`);
          await run('C development',`pkg-config --version
printf '%s\\n' '#include <stdio.h>' 'int main(void){puts("Hello, C!");}' > hello.c
printf 'all:\\n\\tgcc hello.c -o hello\\n' > Makefile
make
./hello >out
grep -Fx 'Hello, C!' out
echo 'int main( {' > bad.c
if gcc bad.c -o bad 2>err; then exit 1; fi
grep -q error err`);
        }
      } finally { vm.destroy(); }
    },{profile,support:fixture('support'),course:fixture('course')});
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
