// Copyright © 2026 Christopher Snow.
// Ported from cuda-python-lab tests/offline.test.mjs; buildOffline now takes the course configuration.
import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,mkdir,writeFile,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {buildOffline} from '../src/build-offline.mjs';
import {validateRelease} from '../src/release-contract.mjs';
import {readReleaseMetadata,MAX_METADATA_AGE} from '../src/release-metadata.mjs';
import {mediaRangeResponse} from '../src/media-range.mjs';
import {cudaPythonLab} from '../presets/cuda-python-lab.mjs';
test('release pins the SPA assets and verifies every offline resource',async()=>{
 const directory=await mkdtemp(join(tmpdir(),'cuda-python-release-'));
 try{
  const build=async text=>{
   await rm(directory,{recursive:true,force:true});await mkdir(directory,{recursive:true});
   await writeFile(join(directory,'index.html'),'<html><head><link rel="stylesheet" href="./styles.css"><script src="./app.mjs"></script></head><body><button type="button" class="button" id="theme">Theme</button></body></html>');
   await writeFile(join(directory,'app.mjs'),text);await writeFile(join(directory,'styles.css'),'body{}');
   return buildOffline(directory,undefined,cudaPythonLab.offline);
  };
  const first=await build('first');assert.deepEqual(await build('first'),first);
  const release=await build('changed');assert.notEqual(release.id,first.id);
  for(const file of release.files){const bytes=await readFile(join(directory,'releases',release.id,file.path));assert.equal(bytes.length,file.bytes);assert.equal(createHash('sha256').update(bytes).digest('hex'),file.sha256);}
  const html=await readFile(join(directory,'index.html'),'utf8');
  assert.ok(html.includes(`./releases/${release.id}/app.mjs`));assert.ok(html.includes(`./releases/${release.id}/offline.mjs`));assert.match(html,/id="app-status-open"/);
  assert.doesNotMatch(await readFile(join(directory,'sw.js'),'utf8'),/skipWaiting|cache\.addAll/);
  for(const bad of [{...release,bytes:0},{...release,id:'main'},{...release,files:[...release.files,release.files[0]]}])assert.throws(()=>validateRelease(bad));
 }finally{await rm(directory,{recursive:true,force:true});}
});

// Added: configuration reaches the generated page and worker, and changes the release ID.
test('the configuration is part of the worker source, the markup and the release identity',async()=>{
 const directory=await mkdtemp(join(tmpdir(),'shell-release-'));
 try{
  const build=async options=>{
   await rm(directory,{recursive:true,force:true});await mkdir(directory,{recursive:true});
   await writeFile(join(directory,'index.html'),'<html><head><script type="module" src="./app.mjs"></script></head><body><header><nav><button type="button" class="button" id="theme">Theme</button></nav></header></body></html>');
   await writeFile(join(directory,'app.mjs'),'export {}');
   const release=await buildOffline(directory,undefined,options);
   return {release,sw:await readFile(join(directory,'sw.js'),'utf8'),html:await readFile(join(directory,'index.html'),'utf8')};
  };
  const a=await build(cudaPythonLab.offline);
  const b=await build({appId:'network-lab',appName:'Network Lab',entryModule:'status.mjs',baseMeta:'lab-base',releaseMeta:'lab-release',releaseParam:'lab-release'});
  assert.notEqual(a.release.id,b.release.id);
  assert.match(a.sw,/^const SHELL_CONFIG = \{"appId":"cuda-python-lab","appName":"CUDA Python Lab","releaseParam":"gpu-release"/);
  assert.match(b.sw,/^const SHELL_CONFIG = \{"appId":"network-lab","appName":"Network Lab","releaseParam":"lab-release"/);
  assert.match(a.html,/Restart reloads your open CUDA Python Lab windows/);assert.match(a.html,/Numba-CUDA-MLIR/);
  assert.ok(b.html.includes(`<meta name="lab-base" content="./"><meta name="lab-release" content="${b.release.id}"><script type="module" src="./releases/${b.release.id}/status.mjs">`));
  assert.doesNotMatch(b.html,/CUDA|gpu-/);
  assert.throws(()=>validateRelease({}));
  await assert.rejects(buildOffline(directory,undefined,{appId:'Bad Id',appName:'x'}),/appId/);
 }finally{await rm(directory,{recursive:true,force:true});}
});

test('published metadata must have a bounded cache age; immutable manifests skip freshness',async()=>{
 const release={schema:1,id:'a'.repeat(64),commit:null,date:null,bytes:3,files:[{path:'index.html',bytes:3,sha256:'b'.repeat(64)}]};
 const response=headers=>new Response(JSON.stringify(release),{headers});
 assert.deepEqual(await readReleaseMetadata(response({})),{release,cacheLifetime:0});
 assert.equal((await readReleaseMetadata(response({Age:'10','Cache-Control':'max-age=600'}))).cacheLifetime,600);
 for(const headers of [{Age:'10'},{Age:'600','Cache-Control':'max-age=600'},{Age:'1','Cache-Control':`max-age=${MAX_METADATA_AGE+1}`},{Age:'x'}])
  await assert.rejects(readReleaseMetadata(response(headers)));
 assert.equal((await readReleaseMetadata(response({Age:'10'}),{immutable:true})).cacheLifetime,0);
 await assert.rejects(readReleaseMetadata(new Response('',{status:404})),/unavailable/);
});

test('saved media answers byte ranges with 206 and invalid ranges with 416',async()=>{
 const full=()=>new Response(new Uint8Array([0,1,2,3,4,5,6,7,8,9]),{status:200});
 const part=await mediaRangeResponse('bytes=2-4',full());
 assert.equal(part.status,206);assert.equal(part.headers.get('Content-Range'),'bytes 2-4/10');assert.deepEqual([...new Uint8Array(await part.arrayBuffer())],[2,3,4]);
 assert.equal((await mediaRangeResponse('bytes=-3',full())).headers.get('Content-Range'),'bytes 7-9/10');
 assert.equal((await mediaRangeResponse('bytes=20-',full())).status,416);
 assert.equal((await mediaRangeResponse(null,full())).status,200);
});
