// SPDX-License-Identifier: MIT
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const src='native/examples/building-libraries-6';
const edits = c => [
 ['starter',c,'abi=1 value=18'],
 ['changed',c.replace('1, 18)','1, 42)'),'abi=1 value=42'],
 ['syntax',c.replace('return 0;', 'return @;'),/error:/],
 ['warning',c.replace('return 0;', 'int unused; return 0;'),/unused/],
 ['local', '#if __has_include("sample.c")\n#error LOCAL_GATE\n#endif\n'+c,/LOCAL_GATE/],
 ['link', 'extern void missing(void);\n'+c.replace('return 0;','missing();return 0;'),/undefined reference/],
 ['exit', c.replace('return 0;', 'return 9;'),/command failed: .*client|exit status 9/],
 ['recovered',c,'abi=1 value=18']
];
const check='python3 tools/library_lab.py --example 6 --manifest-expected "abi=1 value=18"';
async function run(test){
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,args:['--disable-dev-shm-usage']});
 try{
 const server=await require('./fixture.cjs')(process.env.PILOT);
 try {
 const errors=[];
 const page=await browser.newPage({serviceWorkers:'block'});
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>console.log('browser',m.text().slice(0,150)));
 await page.goto('http://127.0.0.1:'+server.address().port+'/index.html');
 const start=Date.now();
 await page.evaluate(()=>harness.start());
 console.log('ready',Date.now()-start);
 const send=line=>page.evaluate(line=>harness.send(line),line);
 const write=(content,path=src+'/main.c')=>page.evaluate(([c,p])=>harness.write(c,p),[content,path]);
 const source=await page.evaluate(()=>harness.source);
 await test({page,send,write,source});
 assert.deepEqual(errors,[]);
 } finally {server.close();server.closeAllConnections()}
 }finally{await browser.close()}
}
function validate(name,r,want,ms){
 console.log(name,ms,r.ok,r.text.slice(-155).replaceAll('\n',' '));
 assert.equal(r.ok,typeof want==='string');
 if(r.ok)assert.equal(r.text,want);
 else assert.match(r.text,want);
}
module.exports={src,edits,check,run,validate};
if(require.main===module)run(async({send,write,source})=>{
 for(const [name,edit,want] of edits(source)){
 await write(edit);let t=Date.now();
 const result=await send('python3 tools/library_lab.py --example 6 --run-only');
 validate(name,result,want,Date.now()-t);
 if(name==='starter'||name==='changed'){
 t=Date.now();validate(name+'-checked',await send(check),name==='starter'?'PASS library lesson 6: abi=1 value=18':/expected .*18.*got .*42/,Date.now()-t);
 }
 }
 const t=Date.now();
 validate('wrong-manifest',await send(check.replace('value=18','value=19')),/disagrees/,Date.now()-t);

 await write(require('node:fs').readFileSync(__dirname+'/prep.sh','utf8'),'/tmp/prep.sh');
 for(const [label,command,want] of [
 ['metadata', "sed -i 's/Version: $(VERSION)/Version: 9.9.9/' native/libraries/sample/Makefile",/pkg-config version/],
 ['exports', "sed -i 's/Version: 9.9.9/Version: $(VERSION)/' native/libraries/sample/Makefile && sed -i 's/sample_get;/other_symbol;/' native/libraries/sample/exports.txt",/exports/]]){
 assert.ok((await send(command)).ok);
 for(const [name,line] of [['fast','bash /tmp/prep.sh build'],['original',check]]){
 const t=Date.now();validate(label+' '+name,await send(line),want,Date.now()-t);
 }
 }
 console.log('PASS original and negative cases');
});
