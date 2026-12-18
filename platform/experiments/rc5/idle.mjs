// SPDX-License-Identifier: MIT
// The caller owns the guest terminal until beforeRun resolves.
export function idleCompiler({signal, probe, delay=1500}) {
  signal.throwIfAborted();
  const cancellation=new AbortController();
  let running, failure, closed=false;
  const timer=setTimeout(()=>{
    if (closed || signal.aborted) return;
    running=Promise.resolve().then(()=>{
      if (!cancellation.signal.aborted) return probe(cancellation.signal);
    }).catch(error=>{failure=error;});
  },delay);

  function stop() {
    closed=true;
    clearTimeout(timer);
    cancellation.abort();
    signal.removeEventListener('abort',stop);
  }
  signal.addEventListener('abort',stop,{once:true});
  return async function beforeRun() {
    stop();
    await running;
    signal.throwIfAborted();
    if (failure) throw failure;
  };
}
