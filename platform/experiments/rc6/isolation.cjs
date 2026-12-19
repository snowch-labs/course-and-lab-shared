// SPDX-License-Identifier: MIT
// For page.evaluate in a fresh test page. Never emit guest identifiers or random bytes.
async function isolation(root) {
  const base = new URL(root, location.href);
  const {restore} = await import(new URL('runtime.mjs', base));
  const {spec} = await import(new URL('trial.mjs', base));
  const guests = [];
  async function launch() {
    const owner = new AbortController();
    const machine = await restore(root, e => owner.abort(e), owner.signal, spec);
    if (!machine) throw Error('Expected restore during isolation test');
    guests.push(machine.guest);
    return machine.guest;
  }
  async function run(guest, command) {
    const result = await guest.run(command);
    if (result.expired || result.status) throw Error('Isolation probe failed');
    return result.out.trim();
  }
  try {
    const a = await launch();
    await run(a, 'echo first > /tmp/rc6-isolation');
    const b = await launch();
    await run(b, 'test ! -e /tmp/rc6-isolation && echo second > /tmp/rc6-isolation');
    if (await run(a, 'cat /tmp/rc6-isolation') !== 'first') throw Error('Shared write');
    const probe = 'cat /proc/sys/kernel/random/uuid /proc/sys/kernel/random/boot_id';
    const [left, right] = await Promise.all([run(a,probe),run(b,probe)]);
    const [x, boot1] = left.split(/\s+/);
    const [y, boot2] = right.split(/\s+/);
    if (![x,y,boot1,boot2].every(item => /^[0-9a-f-]{36}$/.test(item)) || x === y)
      throw Error('Missing or repeated guest random output');
    await a.close();
    guests.shift();
    if (await run(b,'cat /tmp/rc6-isolation') !== 'second') throw Error('Teardown interference');
    return {separateWrites:true, separateRandomOutput:true, independentStop:true, sameBootId:boot1===boot2};
  } finally {
    await Promise.all(guests.map(g => g.close()));
  }
}
module.exports = {isolation};
