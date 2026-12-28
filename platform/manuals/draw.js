// Draws one diagram as static SVG, for adoc.rb: node draw.js <modules dir> <tool>, with the
// diagram's source on stdin and the SVG on stdout. Nothing else is read or written.
//   wavedrom    a WaveDrom register diagram ({reg: [...]}), drawn by WaveDrom's own renderer
//   bytefield   a bytefield-svg diagram (its Clojure-like language), drawn by bytefield-svg
// The tools are npm packages that stage.sh unpacked, at the versions packages.lock pins, into
// <modules dir>. They run at build time only: nothing of them goes into the set.
//
// The SVG is rebuilt from a parse of the tool's output, keeping only the elements and
// attributes below, so that what the shared reader refuses (style sheets, style attributes,
// scripts, event handlers, links) can never pass through, and nothing the tool adds that is not
// drawing (comments, a <title>, <desc> or <metadata>, an XML prolog, its class names) does
// either. A style attribute (bit-field writes one for a field's fill) becomes the same
// presentation attributes; any property outside the list below stops the build.
//
// Only the pinned packages may load: every module that a tool requires must resolve to a file
// in <modules dir> (or be one of Node's built-in modules), so nothing outside the pins runs,
// such as the node-* packages Debian's Node brings into /usr/share/nodejs.
'use strict';
const fs = require('fs');
const Module = require('module');
const path = require('path');
const [modules, tool] = process.argv.slice(2);
const pinned = fs.realpathSync(path.resolve(modules || '.'));
const builtin = new Set(Module.builtinModules);
const resolve = Module._resolveFilename;
Module._resolveFilename = function (request, ...rest) {
  const found = resolve.call(this, request, ...rest);
  if (builtin.has(found) || found.startsWith('node:')) return found;
  const real = fs.realpathSync(found);
  if (!real.startsWith(pinned + path.sep))
    throw new Error(`${request} is ${real}, which is not in the pinned packages (${pinned}): only they may run`);
  return found;
};
const need = name => require(path.join(pinned, name));

const ELEMENTS = new Set(['svg', 'g', 'line', 'rect', 'path', 'polyline', 'polygon', 'circle', 'ellipse', 'text', 'tspan']);
const ATTRIBUTES = new Set(['width', 'height', 'viewBox', 'x', 'y', 'x1', 'y1', 'x2', 'y2', 'dx', 'dy', 'cx', 'cy', 'r', 'rx', 'ry',
  'd', 'points', 'transform', 'fill', 'fill-opacity', 'stroke', 'stroke-width', 'stroke-opacity', 'stroke-linecap',
  'stroke-linejoin', 'stroke-dasharray', 'opacity', 'font-family', 'font-size', 'font-weight', 'font-style',
  'text-anchor', 'dominant-baseline', 'text-decoration', 'baseline-shift', 'xml:space']);
// What a presentation attribute's value may be: numbers, lengths, colours, names, lists.
const VALUE = /^[#0-9A-Za-z.%+\- ,()]*$/;
// Not drawing: namespace declarations (the SVG is in HTML), the tools' class names, bit-field's
// record of which field a box is, and font-width, which is not an SVG attribute (a bytefield
// diagram of the RISC-V debug specification sets it; browsers ignore it).
const dropped = new Set(['xmlns', 'xmlns:xlink', 'xmlns:svg', 'version', 'class', 'field', 'font-width']);

function clean(node) {
  if (typeof node === 'string') return node;
  if (!Array.isArray(node)) throw new Error('unexpected node in the SVG');
  const [name, ...rest] = node;
  if (!ELEMENTS.has(name)) throw new Error(`the diagram has a <${name}> element, which the tool does not keep`);
  const attrs = (rest.length && rest[0] && typeof rest[0] === 'object' && !Array.isArray(rest[0])) ? rest.shift() : {};
  const out = {};
  for (const [key, value] of Object.entries(attrs)) {
    if (key === 'style') {
      for (const decl of String(value).split(';').map(s => s.trim()).filter(Boolean)) {
        const [prop, ...v] = decl.split(':');
        const p = prop.trim(), val = v.join(':').trim();
        if (!ATTRIBUTES.has(p) || p === 'transform') throw new Error(`the diagram has a style property ${p}, which the tool does not keep`);
        out[p] = val;
      }
    } else if (dropped.has(key)) {
      continue;
    } else if (!ATTRIBUTES.has(key)) {
      throw new Error(`the diagram has a ${key} attribute on <${name}>, which the tool does not keep`);
    } else {
      out[key] = String(value);
    }
  }
  for (const [key, value] of Object.entries(out)) {
    if (key !== 'd' && key !== 'points' && key !== 'font-family' && !VALUE.test(value))
      throw new Error(`the diagram has ${key}="${value}", which the tool does not keep`);
    if (/url\s*\(|expression|javascript/i.test(value)) throw new Error(`the diagram has ${key}="${value}"`);
  }
  if (name === 'svg') out.xmlns = 'http://www.w3.org/2000/svg';
  return [name, out, ...rest.map(clean)];
}

function stringify(node) {
  const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  if (typeof node === 'string') return esc(node);
  const [name, attrs, ...kids] = node;
  const a = Object.keys(attrs).sort((x, y) => (x === 'xmlns' ? -1 : y === 'xmlns' ? 1 : 0))
    .map(k => ` ${k}="${esc(attrs[k]).replace(/"/g, '&quot;')}"`).join('');
  return kids.length ? `<${name}${a}>${kids.map(stringify).join('')}</${name}>` : `<${name}${a}/>`;
}

// onml's parser reads the SVG string into [name, attrs, ...children]; it keeps text, and drops
// comments, processing instructions and the doctype.
function parse(svg) {
  const onml = need('onml');
  return onml.parse(svg.replace(/^\s*<\?xml[^>]*\?>/, ''));
}

function draw(source) {
  if (tool === 'wavedrom') {
    const wavedrom = need('wavedrom'), json5 = need('json5'), onml = need('onml');
    const tree = json5.parse(source);
    if (!tree || !Array.isArray(tree.reg)) throw new Error('only WaveDrom register diagrams ({reg: [...]}) are drawn');
    return clean(parse(onml.stringify(wavedrom.renderAny(0, tree, wavedrom.waveSkin))));
  }
  if (tool === 'bytefield') return clean(parse(need('bytefield-svg')(source, {embedded: true})));
  throw new Error(`unknown tool ${tool}`);
}

if (tool === '--versions') {
  const out = {node: process.versions.node};
  for (const name of process.argv.slice(4)) {
    const p = require(path.join(modules, name, 'package.json'));
    out[name] = {version: p.version, license: p.license};
  }
  process.stdout.write(JSON.stringify(out));
} else {
  let source = '';
  process.stdin.setEncoding('utf8');
  process.stdin.on('data', d => { source += d; });
  process.stdin.on('end', () => {
    try {
      process.stdout.write(stringify(draw(source)));
    } catch (e) {
      process.stderr.write(`${e.message}\n`);
      process.exit(1);
    }
  });
}
