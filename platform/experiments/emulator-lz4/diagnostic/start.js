// SPDX-License-Identifier: MIT
const cdp = await page.context().newCDPSession(page);
await cdp.send('Performance.enable');
await cdp.send('Profiler.enable');
await cdp.send('Profiler.setSamplingInterval', {interval:1000});
await cdp.send('Profiler.start');
