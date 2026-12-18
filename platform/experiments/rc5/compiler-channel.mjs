// SPDX-License-Identifier: MIT
// Guest protocol opt-in. UART hints carry no source or result data.
// W requests one disposable compile, C stops it. The worker must also
// cancel at request admission in case the interrupt byte is lost.
export function compilerChannel(vm, signal, {delay=500, observe=()=>{}}={}) {
  signal.throwIfAborted();
  let timer, started=false, armed=false, closed=false;
  function send(byte) {
    try { vm.serial_send_bytes(2, Uint8Array.of(byte)); }
    catch { observe('unavailable'); }
  }
  function receive(byte) {
    const state=({83:'started',68:'done',88:'interrupted',70:'failed'})[byte];
    if(state && started && !closed) {
      if(state!=='started')started=false;
      observe(state);
    }
  }
  function cancel() {
    if(closed)return;
    closed=true;
    clearTimeout(timer);
    if(started)send(67);
    vm.remove_listener('serial2-output-byte',receive);
    signal.removeEventListener('abort',cancel);
  }
  vm.add_listener('serial2-output-byte',receive);
  signal.addEventListener('abort',cancel,{once:true});
  return {
    ready(){
      if(armed||closed)return;
      armed=true;
      timer=setTimeout(()=>{
        if(closed)return;
        started=true;
        send(87);
      },delay);
    },
    cancel
  };
}
