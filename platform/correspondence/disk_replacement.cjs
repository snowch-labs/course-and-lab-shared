// Compare the untouched and private disks on a loopback server without interception.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const code = `import ctypes, _lzma
gmp = ctypes.CDLL("libgmp.so.10")
print("GMP", ctypes.c_char_p.in_dll(gmp,"__gmp_version").value.decode())
try:
    _lzma.LZMACompressor(format=99)
except ValueError as error:
    print("EXT", str(error))
c = _lzma.LZMACompressor()
data = c.compress(b'hello') + c.flush()
assert _lzma.LZMADecompressor().decompress(data)==b'hello'
print('ROUND_TRIP_OK')
`;
async function run() {
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM || '/usr/bin/chromium'});
  try {
    for (const folder of ['site','private']) {
      const page = await browser.newPage({serviceWorkers:'block'});
      await page.goto('http://127.0.0.1:8432/'+folder+'/');
      const text = await page.evaluate(async source=>{
        const {bootProfile} = await import('./profiles.mjs');
        return new Promise((resolve,reject)=>{
          let sent = false, log = '';
          const timer = setTimeout(()=>reject(Error('Timeout '+log)),420000);
          bootProfile('c-dev','./',reject).then(vm=>{
            vm.add_listener('serial0-output-byte',byte=>{
              log = (log+String.fromCharCode(byte)).slice(-2200);
              if (!sent && log.endsWith('# ')) {
                sent = true;
                vm.create_file('/probe.py',new TextEncoder().encode(source)).then(()=>{
                  vm.serial0_send("python3 -ISB /mnt/host/probe.py && echo CHECK''ED || echo PROBE''FAILED\n");
                }).catch(reject);
              }
              if (/\nPROBEFAILED\r?\n/.test(log)) reject(Error(log));
              if (/\nCHECKED\r?\n/.test(log)) {
                clearTimeout(timer);
                vm.destroy();
                resolve(log);
              }
            });
          },reject);
        });
      },code);
      console.log(folder,text.slice(-240));
      assert(text.includes(folder==='site'?'GMP 6.2.1':'GMP 6.2.X'));
      assert(text.includes(folder==='site'?'EXT Invalid container format: 99':'EXT Private container format: 99'));
      assert(text.includes('ROUND_TRIP_OK'));
      await page.close();
    }
  } finally { await browser.close(); }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
