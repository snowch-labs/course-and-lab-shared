import test from 'node:test';
import assert from 'node:assert/strict';
import { EXAMPLES, exampleFile, base, check, catalogue } from './helpers.js';
import { loadYamlFile, validateScenario, validateCatalogue, parseYaml } from '../src/index.js';

for (const ex of EXAMPLES) {
  test(`example ${ex} validates with no errors`, () => {
    const r = validateScenario(loadYamlFile(exampleFile(ex)), { catalogue, baseDir: new URL(`../examples/${ex}/`, import.meta.url).pathname });
    assert.deepEqual(r.errors, []);
  });
}

test('minimal scenario is valid', () => {
  assert.deepEqual(check(base()), { errors: [], warnings: [] });
});

test('built-in service catalogue is valid', () => {
  assert.deepEqual(validateCatalogue(catalogue), []);
  for (const s of ['sshd', 'unbound', 'nsd']) assert.ok(catalogue[s], s);
});

// [title, mutate(doc), expected path, expected message fragment]
const bad = [
  ['unknown network on a host', (d) => { d.hosts.h1.networks = { nope: '10.0.0.1' }; }, 'hosts.h1.networks.nope', "unknown network 'nope'"],
  ['address outside its subnet', (d) => { d.hosts.h1.networks.a = '10.0.9.1'; }, 'hosts.h1.networks.a', 'outside network'],
  ['duplicate address', (d) => { d.hosts.h2.networks.a = '10.0.0.1'; }, 'hosts.h2.networks.a', 'duplicate address 10.0.0.1'],
  ['network address used as host address', (d) => { d.hosts.h1.networks.a = '10.0.0.0'; }, 'hosts.h1.networks.a', 'network address'],
  ['broadcast address used as host address', (d) => { d.hosts.h1.networks.a = '10.0.0.255'; }, 'hosts.h1.networks.a', 'broadcast'],
  ['malformed address', (d) => { d.hosts.h1.networks.a = '10.0.0.999'; }, 'hosts.h1.networks.a', 'IPv4 address'],
  ['host with no network', (d) => { d.hosts.h1.networks = {}; }, 'hosts.h1.networks', 'at least one network'],
  ['host without a networks field', (d) => { delete d.hosts.h1.networks; }, 'hosts.h1.networks', "missing required field 'networks'"],
  ['fault referencing an unknown host', (d) => { d.faults = { f: { apply: [{ host: 'ghost', run: 'true' }], revert: [{ host: 'h1', run: 'true' }] } }; }, 'faults.f.apply[0].host', "unknown host 'ghost'"],
  ['built-in fault referencing an unknown host', (d) => { d.faults = { f: { kind: 'link-down', host: 'ghost', network: 'a' } }; }, 'faults.f.host', "unknown host 'ghost'"],
  ['link fault on a network the host is not on', (d) => { d.networks.b = { subnet: '10.0.1.0/24' }; d.faults = { f: { kind: 'link-down', host: 'h1', network: 'b' } }; }, 'faults.f.network', "not attached to network 'b'"],
  ['service fault for a service the host does not run', (d) => { d.faults = { f: { kind: 'service-stopped', host: 'h1', service: 'sshd' } }; }, 'faults.f.service', "does not run service 'sshd'"],
  ['route fault for a route that does not exist', (d) => { d.faults = { f: { kind: 'route-removed', host: 'h1', to: '10.9.0.0/24' } }; }, 'faults.f.to', "no route '10.9.0.0/24'"],
  ['fault with neither kind nor commands', (d) => { d.faults = { f: { description: 'x' } }; }, 'faults.f', "needs a 'kind'"],
  ['custom fault without revert', (d) => { d.faults = { f: { apply: [{ host: 'h1', run: 'true' }] } }; }, 'faults.f.revert', "missing required field 'revert'"],
  ['netem without delay or loss', (d) => { d.faults = { f: { kind: 'netem', host: 'h1', network: 'a' } }; }, 'faults.f', 'delay'],
  ['netem with a bad duration', (d) => { d.faults = { f: { kind: 'netem', host: 'h1', network: 'a', delay: 'slow' } }; }, 'faults.f.delay', 'duration'],
  ['unknown fault kind', (d) => { d.faults = { f: { kind: 'explode', host: 'h1' } }; }, 'faults.f.kind', 'must be one of'],
  ['check on an unknown host', (d) => { d.checks = { c: { host: 'ghost', run: 'true', expect: { status: 0 } } }; }, 'checks.c.host', "unknown host 'ghost'"],
  ['check with two stdout matchers', (d) => { d.checks = { c: { host: 'h1', run: 'true', expect: { stdout: 'a', contains: 'b' } } }; }, 'checks.c.expect', 'only one of'],
  ['check with an invalid regex', (d) => { d.checks = { c: { host: 'h1', run: 'true', expect: { regex: '(' } } }; }, 'checks.c.expect.regex', 'regular expression'],
  ['check with an empty expect', (d) => { d.checks = { c: { host: 'h1', run: 'true', expect: {} } }; }, 'checks.c.expect', 'must not be empty'],
  ['check as an undeclared user', (d) => { d.checks = { c: { host: 'h1', run: 'true', user: 'bob', expect: { status: 0 } } }; }, 'checks.c.user', "not declared on host 'h1'"],
  ['placeholder naming a foreign network', (d) => { d.checks = { c: { host: 'h1', run: 'ip a show {if:zzz}', expect: { status: 0 } } }; }, 'checks.c.run', '{if:zzz}'],
  ['unknown service', (d) => { d.hosts.h1.services = ['nginx']; }, 'hosts.h1.services[0]', "unknown service 'nginx'"],
  ['unknown field', (d) => { d.hosts.h1.colour = 'red'; }, 'hosts.h1.colour', "unknown field 'colour'"],
  ['wrong version', (d) => { d.version = 2; }, 'version', 'version 1'],
  ['missing version', (d) => { delete d.version; }, 'version', "missing required field 'version'"],
  ['uppercase host name', (d) => { d.hosts.Server = { networks: { a: '10.0.0.9' } }; }, 'hosts', 'invalid key "Server"'],
  ['overlapping subnets', (d) => { d.networks.b = { subnet: '10.0.0.128/25' }; }, 'networks.b.subnet', 'overlaps network'],
  ['subnet with host bits set', (d) => { d.networks.a.subnet = '10.0.0.5/24'; }, 'networks.a.subnet', 'host bits'],
  ['gateway outside attached networks', (d) => { d.hosts.h1.gateway = '192.168.1.1'; }, 'hosts.h1.gateway', 'not inside any network'],
  ['route via an unreachable next hop', (d) => { d.hosts.h1.routes = [{ to: '10.5.0.0/16', via: '172.16.0.1' }]; }, 'hosts.h1.routes[0].via', 'not inside any network'],
  ['unquoted file mode', (d) => { d.hosts.h1.files = { '/etc/x': { content: 'x', mode: 600 } }; }, 'hosts.h1.files./etc/x.mode', 'quote modes'],
  ['file with content and source', (d) => { d.hosts.h1.files = { '/etc/x': { content: 'x', source: 'y' } }; }, 'hosts.h1.files./etc/x', 'not both'],
  ['file with neither content nor source', (d) => { d.hosts.h1.files = { '/etc/x': { mode: '0644' } }; }, 'hosts.h1.files./etc/x', "needs 'content' or 'source'"],
  ['file owned by an undeclared user', (d) => { d.hosts.h1.files = { '/etc/x': { content: 'x', owner: 'bob' } }; }, 'hosts.h1.files./etc/x.owner', "unknown user 'bob'"],
  ['file under /run', (d) => { d.hosts.h1.files = { '/run/x': { content: 'x' } }; }, 'hosts.h1.files./run/x', 'private tmpfs'],
  ['file path with ..', (d) => { d.hosts.h1.files = { '/etc/../x': { content: 'x' } }; }, 'hosts.h1.files./etc/../x', '..'],
  ['file source escaping the scenario directory', (d) => { d.hosts.h1.files = { '/etc/x': { source: '../secret' } }; }, 'hosts.h1.files./etc/x.source', 'relative path inside'],
  ['relative file path', (d) => { d.hosts.h1.files = { 'etc/x': { content: 'x' } }; }, 'hosts.h1.files', 'absolute path'],
  ['duplicate user names', (d) => { d.hosts.h1.users = [{ name: 'al' }, { name: 'al' }]; }, 'hosts.h1.users[1].name', 'duplicate user'],
  ['duplicate uids', (d) => { d.hosts.h1.users = [{ name: 'al', uid: 1000 }, { name: 'bo', uid: 1000 }]; }, 'hosts.h1.users[1].uid', 'duplicate uid'],
  ['passwd file together with users', (d) => { d.hosts.h1.users = [{ name: 'al' }]; d.hosts.h1.files = { '/etc/passwd': { content: 'x' } }; }, 'hosts.h1.files./etc/passwd', 'generated from this host'],
  ['resolver that is not an address', (d) => { d.hosts.h1.resolver = 'dns.example'; }, 'hosts.h1.resolver', 'IPv4 address'],
  ['host key entry for an undeclared key', (d) => { d.hosts.h1.keys = [{ key: 'nope', private: '/root/k' }]; }, 'hosts.h1.keys[0].key', "unknown key 'nope'"],
  ['host key entry installing nothing', (d) => { d.keys = { k: {} }; d.hosts.h1.keys = [{ key: 'k' }]; }, 'hosts.h1.keys[0]', "at least one of 'private'"],
  ['key installed under /tmp', (d) => { d.keys = { k: {} }; d.hosts.h1.keys = [{ key: 'k', private: '/tmp/k' }]; }, 'hosts.h1.keys[0].private', 'private tmpfs'],
  ['key installed over a declared file', (d) => { d.keys = { k: {} }; d.hosts.h1.files = { '/root/k': { content: 'x' } }; d.hosts.h1.keys = [{ key: 'k', private: '/root/k' }]; }, 'hosts.h1.keys[0].private', 'also declared under files'],
  ['key owned by an undeclared user', (d) => { d.keys = { k: {} }; d.hosts.h1.keys = [{ key: 'k', private: '/root/k', owner: 'bob' }]; }, 'hosts.h1.keys[0].owner', "unknown user 'bob'"],
  ['unknown key type', (d) => { d.keys = { k: { type: 'dsa' } }; }, 'keys.k.type', 'must be one of'],
  ['rsa key that is too small', (d) => { d.keys = { k: { type: 'rsa', bits: 512 } }; }, 'keys.k.bits', '>= 2048'],
  ['file under /tmp', (d) => { d.hosts.h1.files = { '/tmp/x': { content: 'x' } }; }, 'hosts.h1.files./tmp/x', 'private tmpfs'],
  ['replace_guest that is not a boolean', (d) => { d.hosts.h1.users = [{ name: 'al', replace_guest: 'yes' }]; }, 'hosts.h1.users[0].replace_guest', 'boolean'],
  ['sshd host key type that is not offered', (d) => { d.hosts.h1.services = [{ name: 'sshd', vars: { host_key_types: ['dsa'] } }]; }, 'hosts.h1.services[0].vars.host_key_types', "'dsa' is not allowed"],
  ['unknown service variable', (d) => { d.hosts.h1.services = [{ name: 'sshd', vars: { port: 22 } }]; }, 'hosts.h1.services[0].vars.port', "unknown variable 'port'"],
  ['unsafe service variable value', (d) => { d.hosts.h1.services = [{ name: 'nsd', vars: { rrl_size: '1; rm -rf /' } }]; }, 'hosts.h1.services[0].vars.rrl_size', 'may only contain'],
  ['service listed twice', (d) => { d.hosts.h1.services = ['sshd', { name: 'sshd' }]; }, 'hosts.h1.services[1]', 'listed twice'],
  ['sshd_config HostKey that the service does not generate', (d) => { d.hosts.h1.files = { '/etc/ssh/sshd_config': { content: 'HostKey /etc/ssh/ssh_host_rsa_key\n' } }; d.hosts.h1.services = ['sshd']; }, 'hosts.h1.files./etc/ssh/sshd_config', 'HostKey /etc/ssh/ssh_host_rsa_key does not match service'],
  ['top level is a list', () => [], '', 'mapping'],
];

for (const [title, mutate, path, fragment] of bad) {
  test(`rejects: ${title}`, () => {
    let doc = base();
    const replaced = mutate(doc);
    if (Array.isArray(replaced) || (replaced && typeof replaced === 'object')) doc = replaced;
    if (title === 'top level is a list') doc = [];
    const { errors } = check(doc);
    assert.ok(errors.length > 0, 'expected at least one error');
    const hit = errors.find((e) => e.path === path && e.message.includes(fragment));
    assert.ok(hit, `no error at path '${path}' containing '${fragment}'; got:\n${JSON.stringify(errors, null, 1)}`);
  });
}

test('forwarding on a single-homed host is only a warning', () => {
  const d = base();
  d.hosts.h1.forwarding = true;
  const r = check(d);
  assert.deepEqual(r.errors, []);
  assert.equal(r.warnings[0].path, 'hosts.h1.forwarding');
});

test('all problems are reported together, each with a path', () => {
  const d = base();
  d.hosts.h1.networks = { nope: '10.0.0.1' };
  d.hosts.h2.networks.a = '10.0.9.9';
  d.checks = { c: { host: 'ghost', run: 'true', expect: { status: 0 } } };
  const { errors } = check(d);
  assert.equal(errors.length, 3);
  for (const e of errors) assert.ok(e.path && e.message);
});

test('source files are checked for existence when a base directory is given', () => {
  const d = base();
  d.hosts.h1.files = { '/etc/x': 'missing.txt' };
  const r = validateScenario(d, { catalogue, baseDir: '/nonexistent-dir' });
  assert.ok(r.errors.some((e) => e.path === 'hosts.h1.files./etc/x.source' && e.message.includes('not found')));
});

test('scenario-local services extend the catalogue and are validated', () => {
  const d = base();
  d.services = { mydaemon: { start: 'mydaemon', stop: 'pkill mydaemon', check: 'pidof mydaemon' } };
  d.hosts.h1.services = ['mydaemon'];
  assert.deepEqual(check(d).errors, []);
  d.services.mydaemon = { start: 'x' };
  const { errors } = check(d);
  assert.ok(errors.some((e) => e.path === 'services.mydaemon.stop' && e.message.includes('missing required')));
});

test('invalid YAML is reported with a line number', () => {
  assert.throws(() => parseYaml('a: [1, 2\nb: 3', 'x.yaml'), /invalid YAML.*line/);
});

test('duplicate YAML keys are rejected', () => {
  assert.throws(() => parseYaml('a: 1\na: 2\n', 'x.yaml'), /invalid YAML/);
});

test('names longer than 32 characters are rejected', () => {
  const d = base();
  d.hosts['x'.repeat(33)] = { networks: { a: '10.0.0.9' } };
  assert.ok(check(d).errors.some((e) => e.message.includes('at most 32')));
});

test('keys and replace_guest are accepted', () => {
  const d = base();
  d.keys = { k: { type: 'ecdsa', comment: 'a key' } };
  d.hosts.h1.users = [{ name: 'al', uid: 2000, replace_guest: true }];
  d.hosts.h1.keys = [{ key: 'k', private: '/home/al/.ssh/id', authorized_keys: '/home/al/.ssh/authorized_keys', owner: 'al' }];
  assert.deepEqual(check(d).errors, []);
});

test('sshd_config HostKey lines that agree with host_key_types are accepted', () => {
  const d = base();
  d.hosts.h1.files = { '/etc/ssh/sshd_config': { content: 'hostkey /etc/ssh/ssh_host_ed25519_key\nHostKey /etc/ssh/ssh_host_rsa_key\n' } };
  d.hosts.h1.services = [{ name: 'sshd', vars: { host_key_types: ['ed25519', 'rsa'] } }];
  assert.deepEqual(check(d).errors, []);
});

test('catalogue templates must refer to declared variables', () => {
  const errs = validateCatalogue({ x: { start: 'a {{nope}}', stop: 'b', check: 'c' } });
  assert.ok(errs.some((e) => e.path === 'x.start' && e.message.includes('{{nope}}')));
});
