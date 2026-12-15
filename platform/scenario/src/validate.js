// Validator: JSON Schema (structure) plus semantic checks (cross-references).
// Every problem is reported as {path, message}; path is dotted, e.g. hosts.client.networks.lan.
import Ajv2020 from 'ajv/dist/2020.js';
import { readFileSync, existsSync } from 'node:fs';
import { dirname, join, resolve, relative, isAbsolute } from 'node:path';
import { fileURLToPath } from 'node:url';
import { serviceRef, resolveVars, templateVars, allowedConfigValues, directiveValues } from './services.js';
import { parseIp, parseCidr, inSubnet, overlaps, formatIp } from './ipv4.js';

const here = dirname(fileURLToPath(import.meta.url));
export const schema = JSON.parse(readFileSync(join(here, '..', 'schema', 'scenario.schema.json'), 'utf8'));

const ajv = new Ajv2020({ allErrors: true, strict: false });
const validateStructure = ajv.compile(schema);
const validateServiceDef = ajv.compile({ ...schema.$defs.service, $defs: schema.$defs });

export const FORMAT_VERSION = 1;
export const RESERVED_PATH_PREFIXES = ['/run', '/var/log', '/tmp']; // private tmpfs in every host
export const PROTECTED_FILES = ['/etc/passwd', '/etc/group', '/etc/shadow', '/etc/hostname'];

function joinPath(base, key) {
  if (typeof key === 'number') return `${base}[${key}]`;
  return base ? `${base}.${key}` : String(key);
}

function ajvPath(instancePath) {
  const parts = instancePath.split('/').slice(1).map((p) => p.replace(/~1/g, '/').replace(/~0/g, '~'));
  let out = '';
  for (const p of parts) out = /^\d+$/.test(p) ? `${out}[${p}]` : out ? `${out}.${p}` : p;
  return out;
}

function describeType(v) {
  if (v === null) return 'null';
  if (Array.isArray(v)) return 'a list';
  if (typeof v === 'object') return 'a mapping';
  if (typeof v === 'number') return `the number ${v}`;
  if (typeof v === 'boolean') return `the boolean ${v}`;
  return `the string ${JSON.stringify(v)}`;
}

function getAt(doc, instancePath) {
  let cur = doc;
  for (const p of instancePath.split('/').slice(1)) {
    if (cur === undefined || cur === null) return undefined;
    cur = cur[p.replace(/~1/g, '/').replace(/~0/g, '~')];
  }
  return cur;
}

function humanize(e, doc) {
  const p = e.params;
  const where = ajvPath(e.instancePath);
  switch (e.keyword) {
    case 'required':
      return { path: joinPath(where, p.missingProperty), message: `missing required field '${p.missingProperty}'` };
    case 'additionalProperties':
      return { path: joinPath(where, p.additionalProperty), message: `unknown field '${p.additionalProperty}'` };
    case 'propertyNames':
      return { path: where, message: `invalid key ${JSON.stringify(p.propertyName)}: ${nameHint()}` };
    case 'pattern': {
      const v = getAt(doc, e.instancePath);
      return { path: where, message: `${patternHint(e)} (got ${describeType(v)})` };
    }
    case 'const':
      return { path: where, message: `must be ${JSON.stringify(p.allowedValue)}; this compiler supports scenario format version 1 only` };
    case 'enum':
      return { path: where, message: `must be one of: ${p.allowedValues.join(', ')}` };
    case 'type': {
      const want = Array.isArray(p.type) ? p.type.join(' or ') : p.type;
      let msg = `must be ${want}, but is ${describeType(getAt(doc, e.instancePath))}`;
      if (/hosts\.[^.]+\.files\.[^.]+\.mode$/.test(where) || where.endsWith('.mode')) msg += ' (quote modes, e.g. "0600": YAML reads 0600 as a decimal number)';
      return { path: where, message: msg };
    }
    case 'minProperties':
      return { path: where, message: `must not be empty` };
    case 'minItems':
      return { path: where, message: `must have at least ${p.limit} item(s)` };
    case 'minimum':
    case 'maximum':
      return { path: where, message: `must be ${e.keyword === 'minimum' ? '>=' : '<='} ${p.limit}` };
    case 'uniqueItems':
      return { path: where, message: 'must not contain duplicates' };
    default:
      return { path: where, message: e.message };
  }
}

function nameHint() {
  return 'use lower-case letters, digits and hyphens, starting with a letter, at most 32 characters (or a valid IPv4 address / absolute path where one is expected)';
}

function patternHint(e) {
  const pat = e.params.pattern;
  if (pat.includes('25[0-5]') && pat.includes('/(')) return 'must be an IPv4 CIDR such as 10.0.1.0/24';
  if (pat.includes('25[0-5]')) return 'must be an IPv4 address such as 10.0.1.10';
  if (pat === '^[a-z]([a-z0-9-]{0,30}[a-z0-9])?$') return 'must be a name: lower-case letters, digits and hyphens, starting with a letter, at most 32 characters';
  if (pat.startsWith('^/')) return 'must be an absolute path using only letters, digits and . _ + @ / -';
  if (pat === '^[0-7]{3,4}$') return 'must be octal permission bits such as "0644"';
  if (pat === '^[0-9.]+$') return 'must be an IPv4 address (or a list of them)';
  if (pat.includes('0-9]+(\\.[0-9]+)?%')) return 'must be a percentage such as "5%"';
  if (pat.includes('us|ms|s')) return 'must be a duration such as "100ms"';
  return `must match ${pat}`;
}

export function validateCatalogue(cat) {
  const errors = [];
  if (cat === null || typeof cat !== 'object' || Array.isArray(cat)) {
    return [{ path: '', message: 'service catalogue must be a mapping of service name to definition' }];
  }
  for (const [name, def] of Object.entries(cat)) {
    if (!/^[a-z]([a-z0-9-]{0,30}[a-z0-9])?$/.test(name)) errors.push({ path: name, message: 'invalid service name' });
    if (def && typeof def === 'object') {
      for (const f of ['start', 'stop', 'check']) {
        for (const v of templateVars(def[f] ?? '')) if (!def.vars?.[v]) errors.push({ path: `${name}.${f}`, message: `uses {{${v}}} but the service declares no variable '${v}'` });
      }
    }
    if (!validateServiceDef(def)) {
      for (const e of validateServiceDef.errors) {
        const h = humanize(e, def);
        errors.push({ path: joinPath(name, h.path), message: h.message });
      }
    }
  }
  return errors;
}

function asList(v) {
  return v === undefined ? [] : Array.isArray(v) ? v : [v];
}

function isSafePath(p) {
  return !p.split('/').some((seg) => seg === '..');
}

function underPrefix(p, prefix) {
  return p === prefix || p.startsWith(prefix + '/');
}

// Resolve a file `owner` to {uid, gid}, or return an error string.
export function resolveOwner(owner, users) {
  const [u, g] = owner.split(':');
  const byName = (n) => (n === 'root' ? { uid: 0, gid: 0 } : users.find((x) => x.name === n));
  let uid;
  let gid;
  if (/^\d+$/.test(u)) uid = Number(u);
  else {
    const found = byName(u);
    if (!found) return { error: `unknown user '${u}' (declare it under this host's users, or use root or a numeric uid)` };
    uid = found.uid;
    gid = found.gid ?? found.uid;
  }
  if (g !== undefined) {
    if (/^\d+$/.test(g)) gid = Number(g);
    else {
      const found = byName(g);
      if (!found) return { error: `unknown group '${g}' (only root and the primary groups of declared users exist)` };
      gid = found.gid ?? found.uid;
    }
  }
  return { uid, gid: gid ?? uid };
}

// Users with uids resolved (explicit uid, otherwise 1000, 1001, ... in declaration order).
export function resolveUsers(host) {
  const out = [];
  let next = 1000;
  const taken = new Set((host.users ?? []).filter((u) => u.uid !== undefined).map((u) => u.uid));
  for (const u of host.users ?? []) {
    let uid = u.uid;
    if (uid === undefined) {
      while (taken.has(next)) next++;
      uid = next++;
    }
    out.push({ name: u.name, uid, gid: uid, home: u.home ?? `/home/${u.name}`, shell: u.shell ?? '/bin/sh', replaceGuest: u.replace_guest === true });
  }
  return out;
}

export function validateScenario(doc, opts = {}) {
  const errors = [];
  const warnings = [];
  const err = (path, message) => errors.push({ path, message });
  const warn = (path, message) => warnings.push({ path, message });

  if (doc === null || typeof doc !== 'object' || Array.isArray(doc)) {
    return { errors: [{ path: '', message: 'a scenario must be a YAML mapping at the top level' }], warnings };
  }

  if (!validateStructure(doc)) {
    // Drop duplicate reports and the follow-on noise from a failed union.
    const seen = new Set();
    for (const e of validateStructure.errors) {
      const h = humanize(e, doc);
      const key = `${h.path}|${h.message}`;
      if (!seen.has(key)) {
        seen.add(key);
        err(h.path, h.message);
      }
    }
    return { errors, warnings };
  }

  const catalogue = { ...(opts.catalogue ?? {}), ...(doc.services ?? {}) };
  const baseDir = opts.baseDir;

  // ---- networks
  const nets = {};
  for (const [name, n] of Object.entries(doc.networks)) {
    const c = parseCidr(n.subnet);
    if (!c) {
      err(`networks.${name}.subnet`, `'${n.subnet}' is not a valid IPv4 CIDR`);
      continue;
    }
    if (c.prefix > 30) err(`networks.${name}.subnet`, `/${c.prefix} is too small for a network with hosts; use /30 or larger`);
    if (c.network !== c.ip) err(`networks.${name}.subnet`, `host bits are set; did you mean ${formatIp(c.network)}/${c.prefix}?`);
    nets[name] = c;
  }
  const netNames = Object.keys(nets);
  for (let i = 0; i < netNames.length; i++) {
    for (let j = i + 1; j < netNames.length; j++) {
      if (overlaps(nets[netNames[i]], nets[netNames[j]])) {
        err(`networks.${netNames[j]}.subnet`, `overlaps network '${netNames[i]}' (${doc.networks[netNames[i]].subnet}); subnets must be distinct`);
      }
    }
  }

  // ---- hosts
  const addrOwner = {}; // `${net}|${ip}` -> host
  const hostnames = {};
  const usersByHost = {};
  for (const [hname, h] of Object.entries(doc.hosts)) {
    const hp = `hosts.${hname}`;
    const users = resolveUsers(h);
    usersByHost[hname] = users;

    if (Object.keys(h.networks).length === 0) err(`${hp}.networks`, 'a host must be attached to at least one network');
    const hostNets = [];
    for (const [net, addr] of Object.entries(h.networks)) {
      const p = `${hp}.networks.${net}`;
      if (!nets[net]) {
        err(p, `unknown network '${net}' (declared networks: ${netNames.join(', ')})`);
        continue;
      }
      hostNets.push(net);
      const ip = parseIp(addr);
      if (ip === null) {
        err(p, `'${addr}' is not a valid IPv4 address`);
        continue;
      }
      if (!inSubnet(ip, nets[net])) {
        err(p, `address ${addr} is outside network '${net}' (${doc.networks[net].subnet})`);
      } else if (ip === nets[net].network) {
        err(p, `address ${addr} is the network address of '${net}'`);
      } else if (ip === nets[net].broadcast) {
        err(p, `address ${addr} is the broadcast address of '${net}'`);
      }
      const key = `${net}|${addr}`;
      if (addrOwner[key] !== undefined) {
        err(p, `duplicate address ${addr} on network '${net}' (also used by host '${addrOwner[key]}')`);
      } else addrOwner[key] = hname;
    }

    const hn = h.hostname ?? hname;
    if (hostnames[hn]) warn(`${hp}.hostname`, `hostname '${hn}' is also used by host '${hostnames[hn]}'`);
    hostnames[hn] = hname;

    if (h.forwarding && Object.keys(h.networks).length < 2) {
      warn(`${hp}.forwarding`, 'forwarding is enabled but the host is on fewer than two networks, so it routes nothing');
    }

    const reachable = (ipStr) => {
      const ip = parseIp(ipStr);
      return ip !== null && hostNets.some((n) => inSubnet(ip, nets[n]));
    };
    if (h.gateway !== undefined) {
      if (!reachable(h.gateway)) err(`${hp}.gateway`, `gateway ${h.gateway} is not inside any network this host is attached to`);
      else if (Object.values(h.networks).includes(h.gateway)) err(`${hp}.gateway`, `gateway ${h.gateway} is this host's own address`);
    }
    (h.routes ?? []).forEach((r, i) => {
      const rp = `${hp}.routes[${i}]`;
      const c = parseCidr(r.to);
      if (!c) err(`${rp}.to`, `'${r.to}' is not a valid IPv4 CIDR`);
      else if (c.network !== c.ip) err(`${rp}.to`, `host bits are set; did you mean ${formatIp(c.network)}/${c.prefix}?`);
      if (!reachable(r.via)) err(`${rp}.via`, `next hop ${r.via} is not inside any network this host is attached to`);
    });
    for (const r of asList(h.resolver)) {
      if (parseIp(r) === null) err(`${hp}.resolver`, `'${r}' is not a valid IPv4 address`);
    }

    // users
    const seenUser = new Set();
    const seenUid = new Set();
    (h.users ?? []).forEach((u, i) => {
      if (seenUser.has(u.name)) err(`${hp}.users[${i}].name`, `duplicate user '${u.name}'`);
      seenUser.add(u.name);
      const r = users[i];
      if (seenUid.has(r.uid)) err(`${hp}.users[${i}].uid`, `duplicate uid ${r.uid}`);
      seenUid.add(r.uid);
      if (u.name === 'root') err(`${hp}.users[${i}].name`, "'root' already exists in every host");
    });

    // private dirs and files
    for (const [i, d] of (h.private_dirs ?? []).entries()) checkHostPath(`${hp}.private_dirs[${i}]`, d, true);
    function checkHostPath(p, path, isDir) {
      if (!isSafePath(path)) err(p, "path must not contain '..'");
      for (const pre of RESERVED_PATH_PREFIXES) {
        if (underPrefix(path, pre)) err(p, `${path} is under ${pre}, which is a private tmpfs in every host; create its contents from a service start command instead`);
      }
      if (path === '/') err(p, 'cannot be the root directory');
      if (isDir && path.endsWith('/') && path.length > 1) err(p, 'directory path must not end with /');
    }
    for (const [path, f] of Object.entries(h.files ?? {})) {
      const fp = `${hp}.files.${path}`;
      checkHostPath(fp, path, false);
      if (path.endsWith('/')) err(fp, 'file path must not end with /');
      if (PROTECTED_FILES.includes(path) && (h.users?.length || path === '/etc/hostname')) {
        err(fp, path === '/etc/hostname' ? 'use the host\'s `hostname` field instead' : `${path} is generated from this host's users; remove either the file or the users`);
      }
      const spec = typeof f === 'string' ? { source: f } : f;
      if (spec.content !== undefined && spec.source !== undefined) err(fp, "give either 'content' or 'source', not both");
      else if (spec.content === undefined && spec.source === undefined) err(fp, "needs 'content' or 'source'");
      if (spec.content !== undefined && spec.content.split('\n').includes('LAB_EOF')) err(`${fp}.content`, 'must not contain a line reading LAB_EOF');
      if (spec.source !== undefined) {
        if (isAbsolute(spec.source) || relative('.', spec.source).startsWith('..')) {
          err(`${fp}.source`, `'${spec.source}' must be a relative path inside the scenario directory`);
        } else if (baseDir && !existsSync(resolve(baseDir, spec.source))) {
          err(`${fp}.source`, `file not found: ${spec.source} (relative to ${baseDir})`);
        }
      }
      if (spec.owner !== undefined) {
        const r = resolveOwner(spec.owner, users);
        if (r.error) err(`${fp}.owner`, r.error);
      }
    }

    // services
    const seenSvc = new Set();
    for (const [i, entry] of (h.services ?? []).entries()) {
      const ref = serviceRef(entry);
      const sp = `${hp}.services[${i}]`;
      if (seenSvc.has(ref.name)) err(sp, `service '${ref.name}' is listed twice`);
      seenSvc.add(ref.name);
      const def = catalogue[ref.name];
      if (!def) {
        err(sp, `unknown service '${ref.name}' (known: ${Object.keys(catalogue).sort().join(', ') || 'none'})`);
        continue;
      }
      const { values, errors: verrs } = resolveVars(def, ref.vars);
      for (const e of verrs) err(`${sp}.vars.${e.key}`, e.message);
      if (def.config_check && !verrs.length) {
        const f = h.files?.[def.config_check.file];
        let text;
        if (typeof f === 'string' && baseDir && existsSync(resolve(baseDir, f))) text = readFileSync(resolve(baseDir, f), 'utf8');
        else if (f && typeof f === 'object' && f.content !== undefined) text = f.content;
        else if (f && typeof f === 'object' && f.source !== undefined && baseDir && existsSync(resolve(baseDir, f.source))) text = readFileSync(resolve(baseDir, f.source), 'utf8');
        if (text !== undefined) {
          const allowed = allowedConfigValues(def.config_check, values);
          for (const v of directiveValues(text, def.config_check.directive)) {
            if (!allowed.includes(v)) err(`${hp}.files.${def.config_check.file}`, `${def.config_check.directive} ${v} does not match service '${ref.name}' (it generates only: ${allowed.join(', ')}); change the file or the service's vars`);
          }
        }
      }
    }
  }

  // Resolve a host reference; returns the host or undefined (error recorded).
  const hostRef = (path, name) => {
    if (!doc.hosts[name]) {
      err(path, `unknown host '${name}' (declared hosts: ${Object.keys(doc.hosts).join(', ')})`);
      return undefined;
    }
    return doc.hosts[name];
  };
  const placeholders = (path, text, hname) => {
    for (const m of text.matchAll(/\{if:([^}]*)\}/g)) {
      if (!doc.hosts[hname]?.networks?.[m[1]]) err(path, `placeholder {if:${m[1]}} names a network that host '${hname}' is not attached to`);
    }
  };
  const checkUser = (path, hname, user) => {
    if (user === undefined) return;
    const h = doc.hosts[hname];
    if (h && !usersByHost[hname].some((u) => u.name === user)) err(path, `user '${user}' is not declared on host '${hname}'`);
  };

  // ---- keys installed on hosts
  for (const [hname, h] of Object.entries(doc.hosts)) {
    const taken = new Set(Object.keys(h.files ?? {}));
    (h.keys ?? []).forEach((k, i) => {
      const kp = `hosts.${hname}.keys[${i}]`;
      if (!doc.keys?.[k.key]) err(`${kp}.key`, `unknown key '${k.key}' (declared keys: ${Object.keys(doc.keys ?? {}).join(', ') || 'none'})`);
      if (k.private === undefined && k.public === undefined && k.authorized_keys === undefined) err(kp, "needs at least one of 'private', 'public' or 'authorized_keys'");
      for (const f of ['private', 'public', 'authorized_keys']) {
        const path = k[f];
        if (path === undefined) continue;
        if (!isSafePath(path)) err(`${kp}.${f}`, "path must not contain '..'");
        for (const pre of RESERVED_PATH_PREFIXES) if (underPrefix(path, pre)) err(`${kp}.${f}`, `${path} is under ${pre}, a private tmpfs in every host`);
        if (taken.has(path) && f !== 'authorized_keys') err(`${kp}.${f}`, `${path} is also declared under files`);
        if (f !== 'authorized_keys') taken.add(path);
        else if (h.files?.[path] !== undefined) err(`${kp}.${f}`, `${path} is also declared under files`);
      }
      if (k.owner !== undefined) {
        const r = resolveOwner(k.owner, usersByHost[hname]);
        if (r.error) err(`${kp}.owner`, r.error);
      }
    });
  }

  // ---- faults
  for (const [fname, f] of Object.entries(doc.faults ?? {})) {
    const fp = `faults.${fname}`;
    const custom = f.apply !== undefined || f.revert !== undefined;
    if (f.kind !== undefined && custom) err(fp, "give either 'kind' or 'apply'/'revert', not both");
    else if (f.kind === undefined && !custom) err(fp, "needs a 'kind' or both 'apply' and 'revert'");
    if (custom && f.kind === undefined) {
      if (!f.apply) err(`${fp}.apply`, "missing required field 'apply'");
      if (!f.revert) err(`${fp}.revert`, "missing required field 'revert' (every fault must be revertible)");
      for (const key of ['apply', 'revert']) {
        (f[key] ?? []).forEach((s, i) => {
          const sp = `${fp}.${key}[${i}]`;
          if (hostRef(`${sp}.host`, s.host)) {
            checkUser(`${sp}.user`, s.host, s.user);
            placeholders(`${sp}.run`, s.run, s.host);
          }
        });
      }
      for (const k of ['host', 'network', 'service', 'to', 'delay', 'jitter', 'loss']) {
        if (f[k] !== undefined) err(`${fp}.${k}`, `'${k}' only applies to built-in fault kinds`);
      }
    }
    if (f.kind !== undefined && !custom) {
      const need = { 'link-down': ['host', 'network'], netem: ['host', 'network'], 'service-stopped': ['host', 'service'], 'route-removed': ['host', 'to'] }[f.kind];
      const allowed = { 'link-down': [], netem: ['delay', 'jitter', 'loss'], 'service-stopped': [], 'route-removed': [] }[f.kind];
      for (const k of need) if (f[k] === undefined) err(`${fp}.${k}`, `missing required field '${k}' for fault kind '${f.kind}'`);
      for (const k of ['network', 'service', 'to', 'delay', 'jitter', 'loss']) {
        if (f[k] !== undefined && !need.includes(k) && !allowed.includes(k)) err(`${fp}.${k}`, `'${k}' is not used by fault kind '${f.kind}'`);
      }
      if (f.kind === 'netem' && f.delay === undefined && f.loss === undefined) err(fp, "netem needs at least one of 'delay' or 'loss'");
      if (f.kind === 'netem' && f.jitter !== undefined && f.delay === undefined) err(`${fp}.jitter`, "'jitter' needs 'delay'");
      const h = f.host === undefined ? undefined : hostRef(`${fp}.host`, f.host);
      if (h) {
        if (f.network !== undefined && !h.networks[f.network]) {
          err(`${fp}.network`, nets[f.network] ? `host '${f.host}' is not attached to network '${f.network}'` : `unknown network '${f.network}'`);
        }
        if (f.service !== undefined && !(h.services ?? []).some((x) => serviceRef(x).name === f.service)) err(`${fp}.service`, `host '${f.host}' does not run service '${f.service}'`);
        if (f.to !== undefined) {
          const known = [];
          if (h.gateway) known.push('default');
          for (const r of h.routes ?? []) known.push(r.to);
          if (!known.includes(f.to)) err(`${fp}.to`, `host '${f.host}' has no route '${f.to}' (it has: ${known.join(', ') || 'none'})`);
        }
      }
    }
  }

  // ---- checks
  for (const [cname, c] of Object.entries(doc.checks ?? {})) {
    const cp = `checks.${cname}`;
    if (hostRef(`${cp}.host`, c.host)) {
      checkUser(`${cp}.user`, c.host, c.user);
      placeholders(`${cp}.run`, c.run, c.host);
    }
    const kinds = ['stdout', 'contains', 'regex'].filter((k) => c.expect[k] !== undefined);
    if (kinds.length > 1) err(`${cp}.expect`, `use only one of stdout, contains, regex (got ${kinds.join(', ')})`);
    if (c.expect.regex !== undefined) {
      try {
        new RegExp(c.expect.regex);
      } catch (e) {
        err(`${cp}.expect.regex`, `not a valid regular expression: ${e.message}`);
      }
    }
  }

  return { errors, warnings };
}

export function formatProblems(list) {
  return list.map((e) => `${e.path || '(root)'}: ${e.message}`).join('\n');
}
