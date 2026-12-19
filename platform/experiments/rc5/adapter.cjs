// SPDX-License-Identifier: MIT
// A trusted local experiment supplies a browser module and pinned, flat assets.
// Keep names in a separate namespace so they cannot override machine inputs.
const {readFileSync,lstatSync} = require('node:fs');
const {join} = require('node:path');

function adapter(root, add) {
  function read(name) {
    const path=join(root,name);
    if (!lstatSync(path).isFile()) throw Error('Expected regular experiment file');
    return readFileSync(path);
  }
  const files=JSON.parse(read('inventory.json'));
  if (!Object.hasOwn(files,'trial.mjs')) throw Error('Missing trial module');
  for (const [name,pin] of Object.entries(files)) {
    if (!/^[a-z0-9][a-z0-9._-]*$/.test(name) || typeof pin!=='string' || !/^[a-f0-9]{64}$/.test(pin))
      throw Error('Invalid experiment inventory');
    add('experiment/'+name,read(name),pin);
  }
}
module.exports={adapter};
