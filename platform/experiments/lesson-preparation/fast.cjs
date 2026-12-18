// SPDX-License-Identifier: MIT
const {run,edits,validate,check,src}=require('./cases.cjs');
const assert=require('node:assert/strict');
const fs=require('node:fs');
run(async({page,send,write,source})=>{
 const script=fs.readFileSync(__dirname+'/prep.sh','utf8');
 await write(script,'/tmp/prep.sh');
 const t0=Date.now();
 await page.evaluate(async ({scriptHash,check})=>{
  const {CodeRunner}=await import('./code-runner.mjs');
  const {machineBackend}=await import('./backends.mjs');
  const invoke=async line=>{const r=await harness.send(line);if(!r.ok)throw Error(r.text);return r.text};
  const hash=async mode=>(await invoke('bash /tmp/prep.sh '+mode)).split(' ')[0];
  const pin=async()=>{if((await invoke('sha256sum /tmp/prep.sh')).split(' ')[0]!==scriptHash)throw Error('changed script');return hash('inputs')};
  globalThis.expected=await pin();
  globalThis.builds=0;
  const machine={
   async boot(){},
   preparation:{
    async fingerprint(id){
     if(id!=='library' || await pin()!==expected)throw Error('unapproved dependency');
     return expected;
    },
    async build(id,{stage}){
     builds++;
     stage('Installing sample library','starting');
     await invoke('bash /tmp/prep.sh build');
     return hash('verify');
    },
    async verify(id,receipt){return receipt===await hash('verify')}
   },
   async exec({source,checked},{stage}){
    stage('Compiling edited client','compiling');
    await harness.write(source,'native/examples/building-libraries-6/main.c');
    const r=await harness.send(checked?check:'bash /tmp/prep.sh run');
    return r.ok?{stdout:r.text}:{programError:true,error:r.text};
   },
   destroy(){harness.stop()}
  };
  const r=globalThis.runner=new CodeRunner({createBackend:machineBackend(()=>machine),timeoutMs:180000});
  r.configure('',{});r.prepareLesson('library');
  r.addEventListener('change',()=>{if(r.failed)console.log(r.reason)});
  r.start();
 },{scriptHash:require('crypto').createHash('sha256').update(script).digest('hex'),check});
 await page.waitForFunction(()=>runner.state==='ready'||runner.failed,null,{timeout:185000});
 assert.deepEqual(await page.evaluate(()=>[runner.state,runner.completedRuns,builds]),['ready',0,1]);
 console.log('build',Date.now()-t0);
 async function submit(name,source,want,checked=false){
  const t=Date.now();
  const r=await page.evaluate(data=>new Promise(resolve=>runner.execute({},'',data,reply=>{
   if(!reply.stage||reply.cancelled)resolve({ok:!reply.error&&!reply.cancelled,text:reply.stdout??reply.error??reply.stage})
  })),{source,checked});
  validate(name,r,want,Date.now()-t);
 }
 for(const [name,edit,want] of edits(source)){
  await submit(name,edit,want);
  if(name==='starter'||name==='changed')await submit(name+'-checked',edit,name==='starter'?'PASS library lesson 6: abi=1 value=18':/expected .*18.*got .*42/,true);
 }
 assert.equal(await page.evaluate(()=>builds),1);
 assert.ok((await send('echo corruption >> /tmp/prepared-38/stage/usr/include/sample.h')).ok);
 await submit('repair',source,'abi=1 value=18');
 assert.equal(await page.evaluate(()=>builds),2);
 assert.ok((await send('echo >> '+src+'/sample.h')).ok);
 await page.evaluate(async()=>{expected=(await harness.send('bash /tmp/prep.sh inputs')).text.split(' ')[0]});
 await submit('updated header',source,'abi=1 value=18');
 assert.equal(await page.evaluate(()=>builds),3);
 assert.ok((await send('echo >> native/libraries/sample/Makefile')).ok);
 await submit('unpinned input',source,/unapproved dependency/);
 assert.equal(await page.evaluate(()=>runner.state),'stopped');
 console.log('PASS prepared');
});
