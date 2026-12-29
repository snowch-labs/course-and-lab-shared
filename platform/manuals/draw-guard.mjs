// Loaded by draw.js with module.register: the ES module side of its guard. An import() (or an
// import of an ES module) that resolves to a file outside the pinned packages' folder, or to
// anything but a file or a Node built-in, is refused, as draw.js refuses a require().
import {realpathSync} from 'node:fs';
import {sep} from 'node:path';
import {fileURLToPath} from 'node:url';

let pinned = null;

export function initialize(data) {
  pinned = data.pinned;
}

export async function resolve(specifier, context, next) {
  const found = await next(specifier, context);
  if (found.url.startsWith('node:')) return found;
  if (!found.url.startsWith('file:'))
    throw new Error(`${specifier} is ${found.url}, which is not in the pinned packages (${pinned}): only they may run`);
  const real = realpathSync(fileURLToPath(found.url));
  if (!real.startsWith(pinned + sep))
    throw new Error(`${specifier} is ${real}, which is not in the pinned packages (${pinned}): only they may run`);
  return found;
}
