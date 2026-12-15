// Compiler: validated scenario object -> {path: {content, mode}} for up.sh, down.sh, faults, checks, manifest.
import { readFileSync } from 'node:fs';
import { resolve, dirname, posix } from 'node:path';
import { parseCidr } from './ipv4.js';
import { ifName, NameRegistry } from './names.js';
import { serviceRef, resolveVars, expand } from './services.js';
import { resolveOwner, resolveUsers, FORMAT_VERSION } from './validate.js';

export const MANIFEST_VERSION = 1;
export const STATE_ROOT = '/run/lab';
const TMPFS_SIZE = '8m';

// POSIX single-quote a string.
export function shq(s) {
  return `'${String(s).replace(/'/g, `'\\''`)}'`;
}

const fnName = (host) => `in_${host.replace(/-/g, '_')}`;

function asList(v) {
  return v === undefined ? [] : Array.isArray(v) ? v : [v];
}

// ---------------------------------------------------------------- model

export function buildModel(doc, catalogue, opts = {}) {
  const name = doc.name;
  const state = `${STATE_ROOT}/${name}`;
  const registry = new NameRegistry();
  const cat = { ...catalogue, ...(doc.services ?? {}) };

  const networks = Object.entries(doc.networks).map(([n, def]) => ({
    name: n,
    subnet: def.subnet,
    prefix: parseCidr(def.subnet).prefix,
    description: def.description,
    bridge: registry.claim(ifName('br-', n), `network ${n}`),
  }));
  const netByName = Object.fromEntries(networks.map((n) => [n.name, n]));

  const hosts = Object.entries(doc.hosts).map(([hname, h]) => {
    const users = resolveUsers(h);
    const ifaces = Object.entries(h.networks).map(([net, addr], idx) => ({
      name: `eth${idx}`,
      network: net,
      address: addr,
      prefix: netByName[net].prefix,
      cidr: `${addr}/${netByName[net].prefix}`,
      veth: registry.claim(ifName('v-', `${hname}-${idx}`), `host ${hname} interface ${idx}`),
    }));
    const services = (h.services ?? []).map((entry) => {
      const ref = serviceRef(entry);
      const def = cat[ref.name];
      const { values } = resolveVars(def, ref.vars);
      return { ...def, name: ref.name, vars: values, start: expand(def.start, values), stop: expand(def.stop, values), check: expand(def.check, values) };
    });

    // ---- filesystem plan
    const privDirs = new Map(); // path -> {seed, uid, gid, mode}
    const addDir = (path, seed, uid = 0, gid = 0) => {
      const prior = privDirs.get(path);
      privDirs.set(path, { seed: seed || prior?.seed || false, uid: prior && uid === 0 ? prior.uid : uid, gid: prior && gid === 0 ? prior.gid : gid });
    };
    for (const d of h.private_dirs ?? []) addDir(d, true);
    for (const s of services) for (const d of s.private_dirs ?? []) addDir(d, true);
    for (const u of users) addDir(u.home, false, u.uid, u.gid);

    const homeOwner = (path) => {
      let best;
      for (const u of users) if ((path === u.home || path.startsWith(u.home + '/')) && (!best || u.home.length > best.home.length)) best = u;
      return best;
    };
    const coveringDir = (path) => {
      let best;
      for (const d of privDirs.keys()) if (path.startsWith(d + '/') && (!best || d.length > best.length)) best = d;
      return best;
    };

    const files = Object.entries(h.files ?? {}).map(([path, f]) => {
      const spec = typeof f === 'string' ? { source: f } : f;
      const dflt = homeOwner(path);
      const owner = spec.owner !== undefined ? resolveOwner(spec.owner, users) : dflt ? { uid: dflt.uid, gid: dflt.gid } : { uid: 0, gid: 0 };
      const asset = `assets/${hname}${path}`;
      const bytes = spec.content !== undefined ? Buffer.from(spec.content, 'utf8') : readFileSync(resolve(opts.baseDir ?? '.', spec.source));
      return { kind: 'asset', path, asset, bytes, mode: spec.mode ?? '0644', uid: owner.uid, gid: owner.gid, cover: coveringDir(path) };
    });
    // generated key material (ssh-keygen at up.sh time): private and public halves, authorized_keys lines
    for (const k of h.keys ?? []) {
      const dflt = (path) => homeOwner(path);
      for (const [field, kind, mode, src] of [['private', 'key', '0600', k.key], ['public', 'key', '0644', `${k.key}.pub`], ['authorized_keys', 'authkey', '0600', `${k.key}.pub`]]) {
        const path = k[field];
        if (path === undefined) continue;
        const d = dflt(path);
        const owner = k.owner !== undefined ? resolveOwner(k.owner, users) : d ? { uid: d.uid, gid: d.gid } : { uid: 0, gid: 0 };
        files.push({ kind, path, src, mode, uid: owner.uid, gid: owner.gid, cover: coveringDir(path) });
      }
    }

    // directories that must exist inside private dirs, owned sensibly
    const subdirs = new Map();
    for (const f of files) {
      if (!f.cover) continue;
      let d = posix.dirname(f.path);
      while (d !== f.cover && d.length > f.cover.length) {
        if (!subdirs.has(d)) {
          const u = homeOwner(d);
          subdirs.set(d, { uid: u ? u.uid : 0, gid: u ? u.gid : 0, mode: posix.basename(d) === '.ssh' ? '0700' : '0755' });
        }
        d = posix.dirname(d);
      }
    }

    const mountMap = new Map();
    for (const d of privDirs.keys()) mountMap.set(d, { kind: 'dir', path: d });
    for (const f of files) if (!f.cover) mountMap.set(f.path, { kind: 'file', path: f.path });
    if (users.length) for (const p of ['/etc/passwd', '/etc/group', '/etc/shadow']) mountMap.set(p, { kind: 'file', path: p });
    const mounts = [...mountMap.values()];
    mounts.sort((a, b) => (a.path < b.path ? -1 : a.path > b.path ? 1 : 0));

    const hostname = h.hostname ?? hname;
    const eh = [];
    eh.push('127.0.0.1 localhost', '::1 localhost ip6-localhost');
    eh.push(`${ifaces[0].address} ${hostname}`);
    for (const [ip, names] of Object.entries(h.etc_hosts ?? {})) eh.push(`${ip} ${asList(names).join(' ')}`);
    const resolv = ['# generated by the scenario compiler'];
    if (h.search?.length) resolv.push(`search ${h.search.join(' ')}`);
    for (const r of asList(h.resolver)) resolv.push(`nameserver ${r}`);

    const enterArgv = ['nsenter', `--net=/run/netns/${hname}`, `--uts=${state}/${hname}.uts`, `--ipc=${state}/${hname}.ipc`, `--pid=${state}/${hname}.pid`, `--mount=${state}/${hname}.mnt`, '--'];
    return {
      name: hname,
      description: h.description,
      hostname,
      ns: hname,
      fn: fnName(hname),
      ifaces,
      forwarding: !!h.forwarding,
      gateway: h.gateway,
      routes: h.routes ?? [],
      users,
      services,
      files,
      privDirs,
      subdirs,
      mounts,
      etcHosts: eh,
      resolv,
      enterArgv,
    };
  });
  const hostByName = Object.fromEntries(hosts.map((h) => [h.name, h]));
  const keys = Object.entries(doc.keys ?? {}).map(([n, k]) => ({ name: n, type: k.type ?? 'ed25519', bits: k.bits, comment: k.comment ?? `${n}@lab` }));
  return { doc, name, state, networks, hosts, hostByName, catalogue: cat, keys };
}


// Shell helper definitions shared by up.sh and the fault scripts. Each waits on a specific condition
// with a bounded timeout and fails loudly (message on stderr, non-zero status) when it is not reached.
const WAIT_HELPERS = {
  wait_for: [
    '# wait_for DESCRIPTION SECONDS COMMAND [ARGS...]: poll (every 0.1 s) until the command succeeds;',
    '# fail with a clear message if it does not within SECONDS (times LAB_TIMEOUT_SCALE). LAB_TRACE_WAIT=1 reports waits that polled.',
    'wait_for() {',
    '    wf_desc=$1; wf_max=$(( $2 * 10 * LAB_TIMEOUT_SCALE )); shift 2; wf_i=0',
    '    until "$@" >/dev/null 2>&1; do',
    '        wf_i=$((wf_i + 1))',
    '        if [ "$wf_i" -ge "$wf_max" ]; then echo "$0: timed out waiting for $wf_desc" >&2; return 1; fi',
    '        sleep 0.1 2>/dev/null || sleep 1',
    '    done',
    '    if [ -n "${LAB_TRACE_WAIT:-}" ] && [ "$wf_i" -gt 0 ]; then echo "wait_for: $wf_desc needed $wf_i polls" >&2; fi',
    '    return 0',
    '}',
  ],
  wait_gone: [
    '# wait_gone DESCRIPTION SECONDS COMMAND [ARGS...]: poll until the command FAILS (something has stopped).',
    'wait_gone() {',
    '    wg_desc=$1; wg_max=$(( $2 * 10 * LAB_TIMEOUT_SCALE )); shift 2; wg_i=0',
    '    while "$@" >/dev/null 2>&1; do',
    '        wg_i=$((wg_i + 1))',
    '        if [ "$wg_i" -ge "$wg_max" ]; then echo "$0: timed out waiting for $wg_desc" >&2; return 1; fi',
    '        sleep 0.1 2>/dev/null || sleep 1',
    '    done',
    '    return 0',
    '}',
  ],
  link_ready: [
    '# link_ready NS IFACE VETH: the interface has carrier, its bridge port is forwarding and no IPv6',
    '# address is still tentative (duplicate address detection finished).',
    'link_ready() {',
    "    ip -n \"$1\" -o link show \"$2\" | grep -q 'state UP' &&",
    "        bridge link show dev \"$3\" | grep -q 'state forwarding' &&",
    '        [ -z "$(ip -n "$1" -6 -o addr show tentative)" ]',
    '}',
  ],
  link_nocarrier: [
    '# link_nocarrier NS IFACE: the interface reports NO-CARRIER (cable pulled).',
    "link_nocarrier() { ip -n \"$1\" -o link show \"$2\" | grep -q 'NO-CARRIER'; }",
  ],
  host_ready: [
    "# host_ready IN_HOST: the host's init (tini) is PID 1, its /proc is mounted and setup has finished.",
    'host_ready() {',
    "    \"$1\" sh -c '[ -e /run/.lab-ready ] && grep -q \"^proc /proc \" /proc/mounts && [ \"$(cat /proc/1/comm)\" = tini ]'",
    '}',
  ],
};
// Every generated script starts with this: one documented knob that widens every timeout.
const SCALE_LINES = [
  '# LAB_TIMEOUT_SCALE (default 1): a positive integer that multiplies every timeout in this script and is',
  '# exported so commands inside hosts can scale their own ($((5 * LAB_TIMEOUT_SCALE))). Use 3 or more on slow machines.',
  'LAB_TIMEOUT_SCALE=${LAB_TIMEOUT_SCALE:-1}',
  'case $LAB_TIMEOUT_SCALE in',
  '    \'\' | *[!0-9]* | 0) echo "$0: LAB_TIMEOUT_SCALE must be a positive integer" >&2; exit 2 ;;',
  'esac',
  'export LAB_TIMEOUT_SCALE',
];
const helperLines = (...names) => names.flatMap((n) => [...WAIT_HELPERS[n], '']);

// ---------------------------------------------------------------- script pieces

function header(model, what) {
  return [
    '#!/bin/sh',
    `# ${what}`,
    `# Generated by the lab platform scenario compiler from scenario '${model.name}' (format version ${FORMAT_VERSION}).`,
    '# Do not edit; change the scenario and compile again.',
    '# shellcheck disable=SC2016,SC2086  # quoting is deliberate: commands run inside hosts and pid lists are split',
  ];
}

function enterFns(model, hostNames) {
  const out = [];
  for (const hn of hostNames) {
    const h = model.hostByName[hn];
    out.push(`${h.fn}() { nsenter --net=/run/netns/${h.ns} --uts="$STATE/${h.name}.uts" --ipc="$STATE/${h.name}.ipc" --pid="$STATE/${h.name}.pid" --mount="$STATE/${h.name}.mnt" -- "$@"; }`);
  }
  return out;
}

// A command string to run in host h, optionally as a user.
function inHost(model, hostName, run, user, timeout) {
  const h = model.hostByName[hostName];
  const t = timeout ? `timeout $((${timeout} * LAB_TIMEOUT_SCALE)) ` : '';
  const cmd = expandIf(h, run);
  if (user) return `${h.fn} ${t}su -s /bin/sh -c ${shq(cmd)} ${user}`;
  return `${h.fn} ${t}sh -c ${shq(cmd)}`;
}

function expandIf(host, text) {
  return text.replace(/\{if:([^}]*)\}/g, (_, net) => host.ifaces.find((i) => i.network === net).name);
}

function stateGuard(model) {
  return [
    `STATE=${STATE_ROOT}/${model.name}`,
    `[ -e "$STATE/up" ] || { echo "scenario '${model.name}' is not up; run up.sh first" >&2; exit 2; }`,
  ];
}

// ---------------------------------------------------------------- up.sh

function genUp(model) {
  const L = [];
  L.push(...header(model, `up.sh: create scenario '${model.name}' (hosts, networks, files, services). Safe to run again.`));
  L.push('set -eu', '', ...SCALE_LINES, '');
  L.push('LAB_DIR=$(cd "$(dirname "$0")" && pwd)');
  L.push(`STATE=${STATE_ROOT}/${model.name}`, '');
  L.push('# Idempotent: remove any earlier instance (or half-built remains) first.');
  L.push('if [ -e "$STATE" ]; then');
  L.push('    sh "$LAB_DIR/down.sh"');
  L.push('fi');
  L.push('# Refuse to start on top of another scenario that uses the same host or network names.');
  for (const h of model.hosts) L.push(`if [ -e /run/netns/${h.ns} ]; then echo "up.sh: network namespace '${h.ns}' already exists (is another scenario up? run its down.sh first)" >&2; exit 1; fi`);
  for (const n of model.networks) L.push(`if [ -e /sys/class/net/${n.bridge} ]; then echo "up.sh: bridge '${n.bridge}' already exists (is another scenario up? run its down.sh first)" >&2; exit 1; fi`);
  L.push('mkdir -p "$STATE"', ': > "$STATE/created"', '');
  L.push('# --- helpers');
  L.push(
    '# ensure_dir/ensure_file create mount targets in the shared guest filesystem and record',
    '# what they created, so down.sh can remove exactly that.',
    'ensure_dir() {',
    '    [ -d "$1" ] && return 0',
    '    ensure_dir "$(dirname "$1")"',
    '    mkdir "$1"',
    '    echo "d $1" >> "$STATE/created"',
    '}',
    'ensure_file() {',
    '    ensure_dir "$(dirname "$1")"',
    '    if [ ! -e "$1" ]; then',
    '        : > "$1"',
    '        echo "f $1" >> "$STATE/created"',
    '    fi',
    '}',
    '# mkd DIR MODE UID GID: create a directory in a host\'s private tree.',
    'mkd() { mkdir -p "$1"; chmod "$2" "$1"; chown "$3:$4" "$1"; }',
    '# seed SRC DST: start a private directory from the guest\'s copy.',
    'seed() { if [ -d "$1" ]; then cp -a "$1/." "$2/"; fi; }',
    '# strip_users SRC DST NAMES IDS: copy SRC to DST without entries named in NAMES or numbered in IDS,',
    '# so a scenario user replaces any same-named or same-numbered account of the guest.',
    'strip_users() {',
    '    cp -p "$1" "$2"',
    `    awk -F: -v names=" $3 " -v ids=" $4 " 'index(names, " " $1 " ") == 0 && index(ids, " " $3 " ") == 0' "$1" > "$2"`,
    '}',
    '# put ASSET DEST MODE UID GID: install a scenario file into a host\'s private tree.',
    'put() { mkdir -p "$(dirname "$2")"; cp "$LAB_DIR/assets/$1" "$2"; chmod "$3" "$2"; chown "$4:$5" "$2"; }',
  );
  const anyServices = model.hosts.some((h) => h.services.length);
  L.push(
    '# putkey KEYFILE DEST MODE UID GID: install a generated key into a host\'s private tree;',
    '# addkey appends a public key line (authorized_keys).',
    'putkey() { mkdir -p "$(dirname "$2")"; cp "$1" "$2"; chmod "$3" "$2"; chown "$4:$5" "$2"; }',
    'addkey() { mkdir -p "$(dirname "$2")"; cat "$1" >> "$2"; chmod "$3" "$2"; chown "$4:$5" "$2"; }',
    '# check_user_clash HOST NAME UID REPLACE: a scenario user must not silently replace a guest account.',
    'check_user_clash() {',
    `    clash=$(awk -F: -v n="$2" -v u="$3" '$1 == n || $3 == u { printf "%s(uid %s) ", $1, $3 }' /etc/passwd)`,
    '    [ -n "$clash" ] || return 0',
    '    if [ "$4" = 1 ]; then',
    '        echo "up.sh: note: host $1: user $2 (uid $3) replaces guest account(s): $clash" >&2',
    '        return 0',
    '    fi',
    '    echo "up.sh: host $1: user $2 (uid $3) collides with guest account(s): $clash- pick another name or uid, or set replace_guest: true on the user" >&2',
    '    return 1',
    '}',
    '',
  );
  L.push(...helperLines('wait_for', 'link_ready', 'host_ready'));
  L.push('');
  L.push(...enterFns(model, model.hosts.map((h) => h.name)));
  L.push('');

  L.push('# ============================================================ networks');
  L.push('# One Linux bridge per network, in the guest root namespace. Bridges carry no IP address:');
  L.push('# the world is closed and no host can reach the guest or the outside through them.');
  for (const n of model.networks) {
    L.push(`# network ${n.name} ${n.subnet}${n.description ? ' - ' + n.description : ''}`);
    L.push(`ip link add ${n.bridge} type bridge`);
    L.push(`ip link set ${n.bridge} up`);
  }
  L.push('');

  L.push('# ============================================================ hosts: namespaces, links, addresses, routes');
  for (const h of model.hosts) {
    L.push(`# ---- host ${h.name}: network namespace '${h.ns}'${h.description ? ' - ' + h.description : ''}`);
    L.push(`ip netns add ${h.ns}`);
    L.push(`ip -n ${h.ns} link set lo up`);
    for (const i of h.ifaces) {
      L.push(`# ${i.name} on network ${i.network}: veth ${i.veth} (guest side, in bridge) <-> ${i.name} (inside ${h.name})`);
      L.push(`ip link add ${i.veth} type veth peer name ${i.name} netns ${h.ns}`);
      L.push(`ip link set ${i.veth} master ${netBridge(model, i.network)} up`);
      L.push(`ip -n ${h.ns} addr add ${i.cidr} dev ${i.name}`);
      L.push(`ip -n ${h.ns} link set ${i.name} up`);
    }
    if (h.forwarding) L.push(`ip netns exec ${h.ns} sysctl -qw net.ipv4.ip_forward=1`);
    if (h.gateway) L.push(`ip -n ${h.ns} route add default via ${h.gateway}`);
    for (const r of h.routes) L.push(`ip -n ${h.ns} route add ${r.to} via ${r.via}`);
  }
  L.push('', '# Links are usable only once the veth has carrier, the bridge port forwards and IPv6 DAD is done.');
  for (const h of model.hosts) for (const i of h.ifaces) L.push(`wait_for ${shq(`link ${i.name} of ${h.name}`)} 10 link_ready ${h.ns} ${i.name} ${i.veth}`);
  L.push('');

  if (model.keys.length) {
    L.push('# ============================================================ generated keys');
    L.push('# Fresh key pairs on every up.sh; they live only under $STATE/keys (removed by down.sh).');
    L.push('mkdir -p "$STATE/keys"', 'chmod 700 "$STATE/keys"');
    for (const k of model.keys) {
      L.push(`ssh-keygen -q -t ${k.type}${k.bits ? ` -b ${k.bits}` : ''} -N '' -C ${shq(k.comment)} -f "$STATE/keys/${k.name}"`);
    }
    L.push('');
  }

  L.push('# ============================================================ hosts: files, users, hostname, private mounts');
  L.push('# Each host gets its own PID, mount, UTS and IPC namespaces (plus its network namespace),');
  L.push('# kept alive by its init process and by bind-mounting the');
  L.push('# namespace files below $STATE. Enter a host with the manifest "enter" command (nsenter).');
  L.push('# /etc/hosts and /etc/resolv.conf come from /etc/netns/<host>/, the same place');
  L.push('# `ip netns exec` reads them from.');
  L.push('ensure_file /etc/hosts', 'ensure_file /etc/resolv.conf', 'ensure_dir /etc/netns');
  for (const h of model.hosts) {
    const fs = (p = '') => `"$STATE/${h.name}/fs${p}"`;
    L.push('', `# ---- host ${h.name}`);
    L.push(`mkdir -p "$STATE/${h.name}"`, `mkdir -p ${fs()}`);
    L.push(`ensure_dir /etc/netns/${h.ns}`);
    L.push(`cat > /etc/netns/${h.ns}/hosts <<'LAB_EOF'`, ...h.etcHosts, 'LAB_EOF');
    L.push(`cat > /etc/netns/${h.ns}/resolv.conf <<'LAB_EOF'`, ...h.resolv, 'LAB_EOF');
    for (const [path, d] of [...h.privDirs.entries()].sort()) {
      L.push(`mkd ${fs(path)} 0755 ${d.uid} ${d.gid}`);
      if (d.seed) L.push(`seed ${path} ${fs(path)}`);
    }
    if (h.users.length) {
      L.push(`# users of ${h.name}: private copies of passwd, group and shadow`);
      for (const u of h.users) L.push(`check_user_clash ${h.name} ${u.name} ${u.uid} ${u.replaceGuest ? 1 : 0}`);
      L.push(`mkdir -p ${fs("/etc")}`);
      const names = h.users.map((u) => u.name).join(' ');
      const ids = h.users.map((u) => u.uid).join(' ');
      L.push(`strip_users /etc/passwd ${fs('/etc/passwd')} ${shq(names)} ${shq(ids)}`, `strip_users /etc/group ${fs('/etc/group')} ${shq(names)} ${shq(ids)}`);
      L.push(`if [ -e /etc/shadow ]; then strip_users /etc/shadow ${fs('/etc/shadow')} ${shq(names)} ' '; else : > ${fs('/etc/shadow')}; fi`);
      for (const u of h.users) {
        L.push(`printf '%s\\n' ${shq(`${u.name}:x:${u.uid}:${u.gid}:${u.name}:${u.home}:${u.shell}`)} >> ${fs('/etc/passwd')}`);
        L.push(`printf '%s\\n' ${shq(`${u.name}:x:${u.gid}:`)} >> ${fs('/etc/group')}`);
        L.push(`printf '%s\\n' ${shq(`${u.name}:*:19000:0:99999:7:::`)} >> ${fs('/etc/shadow')}`);
      }
    }
    for (const [path, d] of [...h.subdirs.entries()].sort()) L.push(`mkd ${fs(path)} ${d.mode} ${d.uid} ${d.gid}`);
    const seenAuth = new Set();
    for (const f of h.files) {
      if (f.kind === 'asset') L.push(`put ${shq(f.asset.replace(/^assets\//, ''))} ${fs(f.path)} ${f.mode} ${f.uid} ${f.gid}`);
      else if (f.kind === 'key') L.push(`putkey "$STATE/keys/${f.src}" ${fs(f.path)} ${f.mode} ${f.uid} ${f.gid}`);
      else {
        if (!seenAuth.has(f.path)) L.push(`putkey /dev/null ${fs(f.path)} ${f.mode} ${f.uid} ${f.gid}`);
        seenAuth.add(f.path);
        L.push(`addkey "$STATE/keys/${f.src}" ${fs(f.path)} ${f.mode} ${f.uid} ${f.gid}`);
      }
    }
    for (const m of h.mounts) L.push(m.kind === 'dir' ? `ensure_dir ${m.path}` : `ensure_file ${m.path}`);
    L.push(`# setup.sh runs as PID 1 of ${h.name}: new UTS, IPC, PID and mount namespaces, already inside its network namespace.`);
    L.push(`cat > "$STATE/${h.name}/setup.sh" <<'LAB_EOF'`);
    L.push('set -e', `hostname ${h.hostname}`);
    L.push('mount -t proc proc /proc');
    L.push('umount -l /sys 2>/dev/null || true', 'mount -t sysfs sysfs /sys 2>/dev/null || true');
    L.push(`for f in /etc/netns/${h.ns}/*; do if [ -e "$f" ]; then mount -o bind "$f" "/etc/\${f##*/}"; fi; done`);
    for (const m of h.mounts) L.push(`mount -o bind ${model.state}/${h.name}/fs${m.path} ${m.path}`);
    L.push(`mount -t tmpfs -o size=${TMPFS_SIZE},mode=0755 tmpfs /var/log`);
    L.push(`mount -t tmpfs -o size=${TMPFS_SIZE},mode=0755 tmpfs /run`);
    L.push(`mount -t tmpfs -o size=${TMPFS_SIZE},mode=1777 tmpfs /tmp`);
    L.push(': > /run/.lab-ready', '# tini reaps orphans and forwards signals; "tail -f /dev/null" is the init\'s only child', 'exec tini -- tail -f /dev/null');
    L.push('LAB_EOF');
    L.push('# /var/log and /tmp are mount targets too (private tmpfs per host)', 'ensure_dir /var/log', 'ensure_dir /tmp');
    for (const x of ['uts', 'ipc', 'pid', 'mnt']) L.push(`: > "$STATE/${h.name}.${x}"`);
    L.push(`# start host ${h.name}: the launcher is killed by down.sh; --kill-child then takes the whole PID namespace with it`);
    L.push(`setsid nsenter --net=/run/netns/${h.ns} -- unshare --uts="$STATE/${h.name}.uts" --ipc="$STATE/${h.name}.ipc" --pid="$STATE/${h.name}.pid" --mount="$STATE/${h.name}.mnt" --fork --kill-child sh -c "$(cat "$STATE/${h.name}/setup.sh")" </dev/null >"$STATE/${h.name}/init.log" 2>&1 &`);
    L.push(`echo $! > "$STATE/${h.name}/launcher.pid"`);
  }
  L.push('', '# A host is ready only when its init is PID 1, /proc is mounted and the private mounts are in place.');
  for (const h of model.hosts) L.push(`wait_for ${shq(`host ${h.name} init and /proc`)} 10 host_ready ${h.fn}`);
  L.push('');

  if (anyServices) {
    L.push('# ============================================================ services');
    for (const h of model.hosts) {
      for (const s of h.services) {
        L.push(`# service ${s.name} on ${h.name}${s.description ? ': ' + s.description : ''}`);
        L.push(`${h.fn} sh -c ${shq(s.start)}`);
        L.push(`wait_for ${shq(`service ${s.name} on ${h.name}`)} 10 ${h.fn} sh -c ${shq(s.check)}`);
      }
    }
    L.push('');
  }
  L.push('echo up > "$STATE/up"', `echo "scenario '${model.name}' is up"`, '');
  return L.join('\n');
}

function netBridge(model, net) {
  return model.networks.find((n) => n.name === net).bridge;
}

// ---------------------------------------------------------------- down.sh

function genDown(model) {
  const L = [];
  L.push(...header(model, `down.sh: remove everything up.sh created for scenario '${model.name}'. Safe to run at any time.`));
  L.push('# Deliberately no "set -e": tear down as much as possible even from a half-built state.', '', ...SCALE_LINES, '');
  L.push(`STATE=${STATE_ROOT}/${model.name}`, '');
  L.push('# kill_host NS NAME: kill the launcher of host NAME. Its init (PID 1 of the host) dies with it',
    '# (unshare --kill-child) and the kernel then kills every other process in the PID namespace.',
    '# Anything still alive in the host\'s network namespace afterwards is killed as a safety net.');
  L.push(
    'kill_host() {',
    '    if [ -f "$STATE/$2/launcher.pid" ]; then kill -9 "$(cat "$STATE/$2/launcher.pid")" 2>/dev/null; fi',
    '    [ -e "/run/netns/$1" ] || return 0',
    '    i=0',
    '    while [ -n "$(ip netns pids "$1" 2>/dev/null)" ] && [ "$i" -lt $((50 * LAB_TIMEOUT_SCALE)) ]; do',
    '        i=$((i + 1))',
    '        sleep 0.1 2>/dev/null || sleep 1',
    '    done',
    '    pids=$(ip netns pids "$1" 2>/dev/null)',
    '    [ -z "$pids" ] || kill -9 $pids 2>/dev/null',
    '    return 0',
    '}',
    '',
  );
  const rev = [...model.hosts].reverse();
  L.push('# ---- processes, namespaces and links, last host first');
  for (const h of rev) {
    L.push(`# host ${h.name}`);
    L.push(`kill_host ${h.ns} ${h.name}`);
    for (const x of ['mnt', 'pid', 'ipc', 'uts']) L.push(`umount "$STATE/${h.name}.${x}" 2>/dev/null || umount -l "$STATE/${h.name}.${x}" 2>/dev/null`);
    L.push('# delete the veths first: removing a namespace destroys its end only asynchronously');
    for (const i of [...h.ifaces].reverse()) L.push(`ip link del ${i.veth} 2>/dev/null`);
    L.push(`ip netns del ${h.ns} 2>/dev/null`);
    L.push(`rm -rf /etc/netns/${h.ns}`);
  }
  L.push('', '# ---- bridges');
  for (const n of [...model.networks].reverse()) {
    L.push(`# network ${n.name}`);
    L.push(`ip link del ${n.bridge} 2>/dev/null`);
  }
  L.push('', '# ---- files and directories that up.sh created in the shared guest filesystem (newest first)');
  L.push('rmdir /etc/netns 2>/dev/null');
  L.push(
    'if [ -f "$STATE/created" ]; then',
    "    sed '1!G;h;$!d' \"$STATE/created\" | while read -r kind path; do",
    '        case $kind in',
    '            f) rm -f "$path" ;;',
    '            d) rmdir "$path" 2>/dev/null ;;',
    '        esac',
    '    done',
    'fi',
    'rm -rf "$STATE"',
    'rmdir /run/lab 2>/dev/null',
    `echo "scenario '${model.name}' is down"`,
    'exit 0',
    '',
  );
  return L.join('\n');
}

// ---------------------------------------------------------------- faults

function faultSteps(model, name, f) {
  // returns {apply: [lines], revert: [lines], hosts: [names], summary}
  const hostsUsed = new Set();
  const helpers = [];
  const use = (h) => hostsUsed.add(h);
  let apply = [];
  let revert = [];
  if (f.kind === undefined) {
    for (const [key, list] of [['apply', f.apply], ['revert', f.revert]]) {
      const out = [];
      for (const s of list) {
        use(s.host);
        out.push(`# on ${s.host}${s.user ? ' as ' + s.user : ''}`);
        out.push(inHost(model, s.host, s.run, s.user));
      }
      if (key === 'apply') apply = out;
      else revert = out;
    }
  } else {
    const h = model.hostByName[f.host];
    use(f.host);
    const iface = f.network ? h.ifaces.find((i) => i.network === f.network) : undefined;
    switch (f.kind) {
      case 'link-down':
        apply = [`# pull the cable: take the guest-side end of ${h.name}'s link to '${f.network}' down;`, `# ${h.name} sees ${iface.name} lose its carrier but keeps its address and routes.`, `ip link set ${iface.veth} down`];
        revert = [`ip link set ${iface.veth} up`, `wait_for ${shq(`link ${iface.name} of ${h.name}`)} 10 link_ready ${h.ns} ${iface.name} ${iface.veth}`];
        // While the cable was out, hosts on this network that tried to talk across it left FAILED or INCOMPLETE
        // neighbour (ARP) entries. Until those time out (about a second), traffic is answered with
        // "Destination Host Unreachable" even though the link works again, so clear them.
        revert.push(`# forget ARP entries that failed while the cable was out, on every host of '${f.network}'`);
        for (const peer of model.hosts) {
          for (const pi of peer.ifaces.filter((x) => x.network === f.network)) {
            revert.push(`ip -n ${peer.ns} neigh flush dev ${pi.name} nud failed`, `ip -n ${peer.ns} neigh flush dev ${pi.name} nud incomplete`);
          }
        }
        apply.push(`wait_for ${shq(`${iface.name} of ${h.name} to lose carrier`)} 10 link_nocarrier ${h.ns} ${iface.name}`);
        helpers.push('wait_for', 'link_ready', 'link_nocarrier');
        hostsUsed.delete(f.host);
        break;
      case 'netem': {
        const args = [];
        if (f.delay) args.push('delay', f.delay, ...(f.jitter ? [f.jitter] : []));
        if (f.loss) args.push('loss', f.loss);
        apply = [`# netem shapes traffic leaving ${iface.name} on ${h.name} (egress only)`, `${h.fn} tc qdisc replace dev ${iface.name} root netem ${args.join(' ')}`];
        revert = [`${h.fn} tc qdisc del dev ${iface.name} root 2>/dev/null || true`];
        break;
      }
      case 'service-stopped': {
        const s = h.services.find((x) => x.name === f.service);
        apply = [`# stop service ${s.name} on ${h.name}, return once it is really down`, `${h.fn} sh -c ${shq(s.stop)}`, `wait_gone ${shq(`service ${s.name} on ${h.name} to stop`)} 10 ${h.fn} sh -c ${shq(s.check)}`];
        revert = [`# start service ${s.name} on ${h.name}, return once its check passes`, `${h.fn} sh -c ${shq(s.start)}`, `wait_for ${shq(`service ${s.name} on ${h.name}`)} 10 ${h.fn} sh -c ${shq(s.check)}`];
        helpers.push('wait_for', 'wait_gone');
        break;
      }
      case 'route-removed': {
        let route;
        if (f.to === 'default') route = { to: 'default', via: h.gateway };
        else route = h.routes.find((r) => r.to === f.to);
        apply = [`# remove route ${route.to} via ${route.via} on ${h.name}`, `${h.fn} ip route del ${route.to}`];
        revert = [`${h.fn} ip route replace ${route.to} via ${route.via}`];
        break;
      }
      default:
        throw new Error(`unknown fault kind ${f.kind}`);
    }
  }
  return { apply, revert, hosts: [...hostsUsed], helpers: [...new Set(helpers)] };
}

function genFaultScript(model, name, f, which, steps) {
  const L = [];
  L.push(...header(model, `Fault '${name}' (${which}): ${f.description ?? (f.kind ? f.kind : 'custom commands')}`));
  L.push('set -eu', '', ...SCALE_LINES, '', ...stateGuard(model), '');
  L.push(...enterFns(model, steps.hosts), '');
  L.push(...helperLines(...steps.helpers));
  L.push(...steps[which]);
  L.push(`echo "fault '${name}' ${which === 'apply' ? 'applied' : 'reverted'}"`, '');
  return L.join('\n');
}

// ---------------------------------------------------------------- checks

function genCheck(model, name, c) {
  const L = [];
  const h = model.hostByName[c.host];
  const exp = c.expect;
  const wantStatus = exp.status ?? 0;
  const trimEnd = (s) => s.replace(/\n+$/, '');
  L.push(...header(model, `Check '${name}': ${c.description ?? ''}`.trimEnd()));
  L.push('# Exit 0 = pass. The observed standard output is printed either way.');
  const expectDesc = [`exit status ${wantStatus}`];
  if (exp.stdout !== undefined) expectDesc.push(`stdout exactly ${JSON.stringify(trimEnd(exp.stdout))}`);
  if (exp.contains !== undefined) expectDesc.push(`stdout containing ${JSON.stringify(exp.contains)}`);
  if (exp.regex !== undefined) expectDesc.push(`stdout matching /${exp.regex}/ (POSIX ERE)`);
  L.push(`# Runs in host ${c.host}${c.user ? ' as ' + c.user : ''}; expects ${expectDesc.join(', ')}.`);
  L.push('', ...SCALE_LINES, '', ...stateGuard(model), '');
  L.push(...enterFns(model, [c.host]), '');
  L.push('fail=0');
  L.push(`out=$(${inHost(model, c.host, c.run, c.user, c.timeout ?? 10)}) && status=0 || status=$?`);
  L.push('printf \'%s\\n\' "$out"');
  L.push(`if [ "$status" -ne ${wantStatus} ]; then echo "check ${name}: expected exit status ${wantStatus}, got $status" >&2; fail=1; fi`);
  if (exp.stdout !== undefined) {
    L.push(`if [ "$out" != ${shq(trimEnd(exp.stdout))} ]; then echo "check ${name}: stdout differs from the expected value" >&2; fail=1; fi`);
  }
  if (exp.contains !== undefined) {
    L.push('case $out in', `    *${shq(exp.contains)}*) ;;`, `    *) echo "check ${name}: stdout does not contain the expected text" >&2; fail=1 ;;`, 'esac');
  }
  if (exp.regex !== undefined) {
    L.push(`if ! printf '%s\\n' "$out" | grep -Eq ${shq(exp.regex)}; then echo "check ${name}: stdout does not match the expected pattern" >&2; fail=1; fi`);
  }
  L.push('exit "$fail"', '');
  return L.join('\n');
}

// ---------------------------------------------------------------- manifest

function genManifest(model, faults, checks) {
  const doc = model.doc;
  return {
    manifest_version: MANIFEST_VERSION,
    scenario: { name: model.name, title: doc.title ?? null, description: doc.description ?? null, format_version: doc.version, requires: doc.requires ?? {} },
    state_dir: model.state,
    scripts: { up: 'up.sh', down: 'down.sh' },
    keys: model.keys.map((k) => ({ name: k.name, type: k.type })),
    networks: model.networks.map((n) => ({ name: n.name, subnet: n.subnet, bridge: n.bridge, description: n.description ?? null })),
    hosts: model.hosts.map((h) => ({
      name: h.name,
      hostname: h.hostname,
      description: h.description ?? null,
      namespace: h.ns,
      forwarding: h.forwarding,
      interfaces: h.ifaces.map((i) => ({ name: i.name, network: i.network, address: i.address, prefix: i.prefix, veth: i.veth })),
      gateway: h.gateway ?? null,
      routes: h.routes.map((r) => ({ to: r.to, via: r.via })),
      users: h.users.map((u) => ({ name: u.name, uid: u.uid, home: u.home, shell: u.shell })),
      services: h.services.map((s) => ({ name: s.name, description: s.description ?? null, vars: s.vars })),
      enter: {
        argv: h.enterArgv,
        command: h.enterArgv.join(' '),
        shell: [...h.enterArgv, '/bin/sh'],
        note: 'Append the program and arguments to run inside this host. Needs root in the guest.',
      },
    })),
    faults: faults.map((f) => ({ name: f.name, description: f.description ?? null, kind: f.kind ?? 'custom', apply: `faults/${f.name}.apply.sh`, revert: `faults/${f.name}.revert.sh`, hosts: f.hosts })),
    checks: checks.map((c) => ({ name: c.name, description: c.description ?? null, host: c.host, script: `checks/${c.name}.sh` })),
  };
}

// ---------------------------------------------------------------- entry point

// Returns Map<relative path, {content: string|Buffer, mode: number}> in sorted order.
export function compile(doc, catalogue, opts = {}) {
  const model = buildModel(doc, catalogue, opts);
  const out = new Map();
  const add = (p, content, mode = 0o644) => out.set(p, { content, mode });

  add('up.sh', genUp(model), 0o755);
  add('down.sh', genDown(model), 0o755);

  const faultInfo = [];
  for (const [name, f] of Object.entries(doc.faults ?? {})) {
    const steps = faultSteps(model, name, f);
    add(`faults/${name}.apply.sh`, genFaultScript(model, name, f, 'apply', steps), 0o755);
    add(`faults/${name}.revert.sh`, genFaultScript(model, name, f, 'revert', steps), 0o755);
    faultInfo.push({ name, description: f.description, kind: f.kind, hosts: f.kind === 'link-down' ? [f.host] : steps.hosts });
  }
  const checkInfo = [];
  for (const [name, c] of Object.entries(doc.checks ?? {})) {
    add(`checks/${name}.sh`, genCheck(model, name, c), 0o755);
    checkInfo.push({ name, description: c.description, host: c.host });
  }
  for (const h of model.hosts) for (const f of h.files) if (f.kind === 'asset') add(f.asset, f.bytes);

  add('manifest.json', JSON.stringify(genManifest(model, faultInfo, checkInfo), null, 2) + '\n');
  return new Map([...out.entries()].sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0)));
}
