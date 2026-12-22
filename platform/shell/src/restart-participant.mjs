// Adapt the shared two-phase restart protocol to this hash-routed course.
// Every open tab must save successfully before the worker switches releases.
// One participant per document: call createRestartParticipant once, at load.
export const defaultSnapshot={
  lock:['main','.site-header','.course-navigation'],
  details:'main details',
  controls:'main input,main select,main textarea:not([readonly])',
  restoreSkip:[],
};
export function createRestartParticipant({appId,stripParams=['download','gpu-release'],snapshot:selectors={},
  text:custom={}}={}) {
if(typeof appId!=='string'||!/^[a-z0-9][a-z0-9-]*$/.test(appId))throw new Error('createRestartParticipant needs an appId.');
const select={...defaultSnapshot,...selectors};
const text={notReady:'Wait for each lesson to load and finish typing before restarting.',
  storageFailed:'This window could not save its work. Allow browser storage and retry.',
  alreadyRestarting:'This window is already restarting.',cancelled:'Restart cancelled.',...custom};
const readingURL=new URL(location.href);
for(const name of stripParams)readingURL.searchParams.delete(name);
const legacyKey=appId+':restart:'+readingURL.pathname+readingURL.search;
const key = legacyKey + ':reading-v2';
let hook, composing=false, lock, timer;
function registerReadingState(value) { hook=value; }
function legacyReadingWork() {
  try { return JSON.parse(sessionStorage.getItem(legacyKey))?.work; } catch { return null; }
}
// Browser storage may be blocked. Reading sessionStorage itself then throws.
function forget(name) { try { sessionStorage.removeItem(name); } catch { /* Nothing was kept there. */ } }
function clearLegacyReadingWork() { forget(legacyKey); }
function readPosition() {
  try { const value=JSON.parse(sessionStorage.getItem(key) ?? sessionStorage.getItem(legacyKey));return value?.schema===1&&value.hash===location.hash?value:null; } catch {return null;}
}
let position = readPosition();
function savedReadingState() { return position?.hash === location.hash ? position : null; }
function snapshot() {
  if(!hook||composing||document.readyState!=='complete')throw new Error(text.notReady);
  const guard={reason:''};dispatchEvent(new CustomEvent(appId+':before-restart',{detail:guard}));
  if(guard.reason)throw new Error(guard.reason);
  const value={schema:1,hash:location.hash,scroll:[scrollX,scrollY],
    details:[...document.querySelectorAll(select.details)].map(el=>[el.id,el.open]),
    controls:[...document.querySelectorAll(select.controls)].map(el=>[el.id,el.value])};
  const encoded=JSON.stringify(value);sessionStorage.setItem(key,encoded);
  if(sessionStorage.getItem(key)!==encoded)throw new Error(text.storageFailed);
}
async function saveReadingState() { await hook?.flush(); snapshot(); }
function unlock(){clearTimeout(timer);lock=null;for(const selector of select.lock){const el=document.querySelector(selector);if(el)el.inert=false;}}
addEventListener('compositionstart',()=>{composing=true;});addEventListener('compositionend',()=>{composing=false;});
navigator.serviceWorker?.addEventListener('message',async ({data,ports})=>{
  if(data?.type==='PREPARE_RESTART') {
    if(lock){ports[0].postMessage({ready:false,error:text.alreadyRestarting});return;}
    try {
      lock=data.token;
      for(const el of document.querySelectorAll(select.lock.join(',')))el.inert=true;
      timer=setTimeout(unlock,12000);
      await saveReadingState();
      if(lock!==data.token)throw Error(text.cancelled);
      ports[0].postMessage({ready:true});
    }catch(error){if(lock===data.token)unlock();ports[0].postMessage({ready:false,error:error.message});}
  }
  if(data?.type==='ABORT_RESTART'&&data.token===lock){unlock();forget(key);}
  if(data?.type==='COMMIT_RESTART'&&data.token===lock)location.reload();
});
function restoreReadingState() {
  const value=savedReadingState();if(!value)return;
  for(const [id,open] of value.details){const el=document.getElementById(id);if(el)el.open=open;}
  for(const [id,saved] of value.controls){if(select.restoreSkip.includes(id))continue;const el=document.getElementById(id);if(el&&el.value!==saved){el.value=saved;el.dispatchEvent(new Event('input'));}}
  requestAnimationFrame(()=>scrollTo(...value.scroll));
  position = null;
  forget(key);
}

addEventListener('pagehide',event=>{if(!lock&&!event.persisted)try{snapshot();}catch{/* Durable drafts remain when a per-tab reading snapshot is unavailable. */}});
return {registerReadingState,legacyReadingWork,clearLegacyReadingWork,savedReadingState,saveReadingState,restoreReadingState};
}
