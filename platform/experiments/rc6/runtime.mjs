// SPDX-License-Identifier: MIT
// A capture runs on a blank loopback document before any lesson is loaded.
import {bootProfile,machineKey,tryPrepared} from './loader.mjs';
import {initializeSession} from './session.mjs';
import {connect} from '../guest.mjs';
import {ping} from './ping.mjs';

function local(root) {
  if (location.hostname !== '127.0.0.1' || new URL(root,location.href).origin !== location.origin)
    throw Error('Private benchmark only');
}

async function helper(pin,signal) {
  const response=await fetch(new URL('session',import.meta.url),{signal,redirect:'error'});
  if(!response.ok || response.headers.get('Content-Length') !== '25968') throw Error('Missing helper');
  const bytes=new Uint8Array(await response.arrayBuffer());
  const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
  if (digest.toHex() !== pin) throw Error('Session helper mismatch');
  return bytes;
}

export async function capture(root,prepare,stagePin) {
  local(root);
  if(location.pathname!=='/blank' || localStorage.length || document.cookie)
    throw Error('Capture requires a clean browser');
  const owner = new AbortController();
  const vm = await bootProfile('c-dev',root,e=>owner.abort(e),{compilerEvents:true,signal:owner.signal});
  try {
    const guest = connect(vm);
    await guest.ready;
    await prepare(vm,guest);
    if(stagePin){
      await vm.create_file('/session',await helper(stagePin,owner.signal));
      const r=await guest.run('cp /mnt/host/session /tmp/session && chmod 700 /tmp/session');
      if(r.status || r.expired)throw Error('Helper installation failed');
    }
    await new Promise(done=>setTimeout(done,150));
    owner.signal.throwIfAborted();
    const bytes = new Uint8Array(await vm.save_state());
    return {machine:machineKey(),encoded:bytes.toBase64()};
  } finally { await vm.destroy(); }
}

export async function restore(root,fail,signal,spec) {
  // Capture stays local. The loader authorises sealed hosted restores.
  spec = Object.freeze({...spec});
  let guest;
  const vm = await tryPrepared(root,fail,signal,spec,async (machine,attempt)=>{
    performance.mark('loaded');
    const program=spec.staged ? null : await helper(spec.helper,attempt);
    await initializeSession(machine,attempt,program,{staged:spec.staged});
    performance.mark('fresh');
    guest = connect(machine);
    // The original readiness line preceded save_state. Reopen the serial channel
    // only after the clock and nonce check. Require a real agent round trip.
    machine.serial0_send("echo AGENT-READY > /dev/ttyS1\n");
    await guest.ready;
    attempt.throwIfAborted();
    if (spec.ping === true) return ping(machine,attempt);
    const probe=await guest.run('printf ready');
    if(probe.expired || probe.status || probe.out!=='ready')throw Error('Agent probe failed');
    attempt.throwIfAborted();
  });
  return vm ? {vm,guest} : null;
}
