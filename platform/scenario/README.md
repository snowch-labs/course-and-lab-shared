# Scenario format and compiler

A scenario is a YAML file that declares hosts, networks, services, files,
faults and checks. The compiler turns it into plain POSIX shell scripts that
run inside the one Linux guest, where each "host" is a set of Linux
namespaces. This is the topology layer (4.2) of the
[design brief](../../docs/platform-design-brief.md).

```
scenario.yaml --node bin/scenario.js build--> out/
                                  up.sh               create everything (idempotent)
                                  down.sh             tear everything down
                                  faults/NAME.apply.sh, NAME.revert.sh
                                  checks/NAME.sh      exit 0 = pass, prints the observed value
                                  assets/HOST/PATH    file contents that up.sh installs
                                  manifest.json       hosts, addresses, how to enter each host
```

The whole `out/` directory is what the machine layer ships into the guest
(`up.sh` reads `assets/` next to itself). The scripts need root.

## Usage

```
npm install                                        # ajv and yaml
node bin/scenario.js validate examples/routed-lan/scenario.yaml
node bin/scenario.js build    examples/routed-lan/scenario.yaml -o /tmp/routed-lan
npm test
```

`validate` prints one `error: <path>: <message>` line per problem (all of
them, not just the first) and exits 1 if there are any; `--json` gives
`{ok, errors: [{path, message}], warnings}`. `build` validates first and
writes nothing if the scenario is invalid. It replaces an existing output
directory only if that directory is empty or holds an earlier build. In the
guest:

```
sh up.sh                      # build the world (runs down.sh first if one exists)
sh checks/reaches-pc-b.sh     # exit 0 and prints what it saw
sh faults/slow-link.apply.sh  # break something; .revert.sh puts it back
sh down.sh                    # remove everything
```

From JavaScript: `import { compileFile, validateScenario, compile } from './src/index.js'`.
`compileFile(path)` returns `{files: Map<relative path, {content, mode}>, warnings, doc}` or
throws `ScenarioError` (with `.problems`). Compilation is deterministic: the same
input gives byte-identical output, so the output can be diffed and golden-tested.

Files: `schema/scenario.schema.json` (JSON Schema, structure), `src/validate.js`
(cross-reference checks), `src/compile.js`, `catalogue/services.yaml` (built-in services),
`examples/`, `test/`.

## Format reference (version 1)

Every top-level file has `version: 1`. Unknown fields are errors, so typos are
caught. Names (`name`, network names, host names, fault and check names,
service names) are lower-case letters, digits and hyphens, start with a
letter, and are at most 32 characters. IPv4 only in version 1.

### Top level

| Field | Required | Meaning |
| --- | --- | --- |
| `version` | yes | Must be `1`. |
| `name` | yes | Scenario name. State lives in `/run/lab/<name>`. |
| `title`, `description` | no | Free text for the UI. |
| `requires` | no | `{arch: any\|i386\|x86_64\|aarch64\|riscv64, cpus: n, memory_mb: n}`. Not enforced; passed to the manifest for the machine layer. |
| `networks` | yes | Map of network name to `{subnet, description?}`. |
| `keys` | no | Key pairs generated in the guest each time `up.sh` runs (below). |
| `services` | no | Scenario-local service definitions, merged over the built-in catalogue. |
| `hosts` | yes | Map of host name to host (below). |
| `faults` | no | Map of fault name to fault (below). |
| `checks` | no | Map of check name to check (below). |

### `networks.<name>`

`subnet`: an IPv4 CIDR with no host bits set, `/30` or larger. Subnets must not
overlap. Each network becomes one Linux bridge (`br-<name>`) in the guest root
namespace. Bridges have no IP address and nothing connects them to the guest or
the outside: the world is closed.

### `hosts.<name>`

| Field | Default | Meaning |
| --- | --- | --- |
| `networks` | required, at least one | Map of network name to this host's IPv4 address on it. One interface per entry: `eth0`, `eth1`, ... in the order written. The prefix length comes from the network. Addresses must be inside the subnet, not the network or broadcast address, and unique per network. |
| `hostname` | the host name | UTS hostname inside the host. |
| `description` | none | Free text. |
| `forwarding` | `false` | `true` sets `net.ipv4.ip_forward=1`: the host is a router. A host on two networks without it is a dual-homed machine that does not forward (a jump host, for example). Warning if set on a single-homed host. |
| `gateway` | none | Default route next hop; must be inside an attached network. |
| `routes` | `[]` | Static routes: `[{to: CIDR, via: IP}, ...]`; `via` must be on an attached network. |
| `resolver` | none | Address or list of addresses written as `nameserver` lines. With no `resolver` the host's `/etc/resolv.conf` is empty (closed world: it does not inherit the guest's). |
| `search` | none | Search domains for `resolv.conf`. |
| `etc_hosts` | none | Map of address to name or list of names, appended to the host's `/etc/hosts`, which always starts with `localhost` and the host's own name at its first address. |
| `users` | `[]` | `[{name, uid?, home?, shell?, replace_guest?}]`. `uid` defaults to 1000, 1001, ... in order; the primary group has the same number and name; `home` defaults to `/home/<name>`; `shell` to `/bin/sh`. The account has no password (`*` in shadow), so key authentication works and password login does not. If the guest already has an account with the same name or uid, `up.sh` stops with an error naming it, unless that user sets `replace_guest: true` (see Guest account collisions). The host gets its own `/etc/passwd`, `/etc/group` and `/etc/shadow` (the guest's, minus any same-named or same-numbered entry, plus these users) and a private home directory. |
| `private_dirs` | `[]` | Directories this host gets its own writable copy of, seeded from the guest's copy. Services add their own (sshd: `/etc/ssh`). Use for config directories. |
| `keys` | `[]` | Install generated keys: `[{key, private?, public?, authorized_keys?, owner?}]` (below). |
| `files` | `{}` | Map of absolute path to content (below). |
| `services` | `[]` | Service names from the catalogue or this scenario's `services`, each either `sshd` or `{name: sshd, vars: {host_key_types: [ed25519, rsa]}}` to override the service's variables; started in the order written, after everything else is set up. |

`files.<path>` is either a string (shorthand for `source`) or:

| Field | Default | Meaning |
| --- | --- | --- |
| `content` | | Inline text. Give exactly one of `content` or `source`. |
| `source` | | Path relative to the scenario file. Must not leave its directory. |
| `mode` | `"0644"` | Octal permission bits, **quoted** (`0600` unquoted is read by YAML as a decimal number and rejected). |
| `owner` | the user whose home contains the path, otherwise `root` | `user` or `user:group`, where the names are `root` or users declared on this host (a user's group is the group of the same name), or numeric ids. |

Parent directories are created as needed, owned by the home's user inside a
home directory (mode `0700` for `.ssh`) and by root elsewhere. Paths may not
contain `..`, may not be under `/run`, `/var/log` or `/tmp` (private tmpfs mounts, see below),
and `/etc/passwd`, `/etc/group`, `/etc/shadow` and `/etc/hostname` are reserved
when the host declares users or sets `hostname`.

### `keys` (generated key material)

```yaml
keys:
  alice: {type: ed25519, comment: "alice@client"}   # type: ed25519 (default) | rsa | ecdsa; bits (rsa); comment
hosts:
  client:
    keys: [{key: alice, private: /home/alice/.ssh/id_ed25519, public: /home/alice/.ssh/id_ed25519.pub}]
  server:
    keys: [{key: alice, authorized_keys: /home/alice/.ssh/authorized_keys}]
```

`up.sh` runs `ssh-keygen` for each declared key (into `/run/lab/<name>/keys`, mode 0700, removed by
`down.sh`) and installs the pieces named by each host entry: `private` (mode 0600), `public`
(0644) and `authorized_keys` (the public key is appended, file mode 0600; several entries naming the
same file append in order). `owner` works like it does for files and defaults to the user whose home
contains the path. Key names must exist under top-level `keys`; the same key can go to several hosts.

Design choice: keys are generated at `up.sh` time inside the guest, not at compile time. A
compile-time key (even a deterministic one derived from a seed) would put a private key into the
build output and the golden files, which is exactly what secret scanners flag and what a course on SSH
should not model. Generating in the guest keeps golden files meaningful (they contain the
`ssh-keygen` and install commands, nothing secret and nothing random), gives every reset fresh keys, and
needs only `ssh-keygen`, which any SSH scenario's image has anyway. The cost is that a lesson cannot
quote a fixed key fingerprint; checks should compare keys on the hosts (for example the fingerprint
of a file) instead.

### `services` (catalogue entries)

```yaml
sshd:
  description: OpenSSH server
  private_dirs: [/etc/ssh]       # optional
  start: 'ssh-keygen -A && mkdir -p /run/sshd && /usr/sbin/sshd -f /etc/ssh/sshd_config'
  stop:  'kill "$(cat /run/sshd.pid)"'
  check: 'kill -0 "$(cat /run/sshd.pid)"'
```

A service may also declare `vars` (named parameters with a `default` and optional `choices`; `{{name}}` in
`start`/`stop`/`check` is replaced, lists joined with spaces) and `config_check` (every value of a directive in a
config file the scenario supplies must be one the service generates; the validator reports mismatches).
All three commands are shell commands run with `sh -c` as root inside the host.
`start` must return with the daemon in the background. `check` must exit 0 only when
the daemon is really serving (pid file alive and port listening; the built-in entries use `ss`);
`up.sh` and the service faults wait up to 10 seconds on it and fail loudly otherwise. A service is entirely
described by these commands plus the config files the scenario provides, so
the compiler knows nothing about sshd, Unbound or NSD. Built-in entries are in
`catalogue/services.yaml` (`sshd`, `unbound`, `nsd`); the comments there state
the contract (config path, pid file in `/run`). Use `--catalogue FILE` on the command line to
replace the built-in file, or define `services:` in the scenario to add or
override single entries.

Built-in service variables:

| Service | Variable | Default | Effect |
| --- | --- | --- | --- |
| `sshd` | `host_key_types` | `[ed25519]` | Host key types generated at start (`ed25519`, `ecdsa`, `rsa`). Any `HostKey` lines in the scenario's `/etc/ssh/sshd_config` must name only these keys (`/etc/ssh/ssh_host_<type>_key`) or the validator rejects the host. Keys copied from the guest are deleted first so every host has its own. `ssh-keygen -A` is not used: it generates an RSA 3072 key, which takes 30 to 200 s in an emulated guest. |
| `nsd` | `rrl_size` | `1000` | NSD is started with a generated `/run/nsd-lab.conf` that sets this `rrl-size`, then includes the scenario's `/etc/nsd/nsd.conf` (which may override it). Debian's default of 1,000,000 costs about 27 MB of shared memory per instance. Measured on an x86-64 host: proportional memory of one NSD went from 39.9 MB to 8.9 MB. The effect in the 32-bit emulated guest has not been measured. |
| `nsd` | `control_enable` | `no` | `remote-control: control-enable`; `yes` needs keys in the scenario's own config. |

### `faults.<name>`

A fault is reversible: `<name>.apply.sh` breaks something and `<name>.revert.sh`
restores it. Give either a built-in `kind` or explicit `apply` and `revert` lists.

Built-in kinds:

| `kind` | Fields | Effect |
| --- | --- | --- |
| `link-down` | `host`, `network` | Takes the guest-side end of the host's veth for that network down. The host sees `NO-CARRIER` on its interface (like a pulled cable) but keeps its addresses and routes. Revert brings it up. |
| `netem` | `host`, `network`, `delay?`, `jitter?`, `loss?` | `tc qdisc replace dev ethN root netem ...` inside the host (egress of that interface only; apply it to both ends for symmetric delay). `delay`/`jitter` like `200ms`, `loss` like `5%`. Needs at least `delay` or `loss`. Revert deletes the qdisc. |
| `service-stopped` | `host`, `service` | Runs the service's `stop`; revert runs its `start`. |
| `route-removed` | `host`, `to` | `to` is `default` (the host's `gateway`) or one of its `routes[].to`. Revert re-adds it with `ip route replace`. |

Custom faults:

```yaml
faults:
  port-blocked:
    description: firewall drops port 22 on the server
    apply:
      - {host: server, run: "nft add table inet lab && nft add chain inet lab input '{ type filter hook input priority 0; }' && nft add rule inet lab input tcp dport 22 drop"}
    revert:
      - {host: server, run: "nft delete table inet lab"}
```

Each step is `{host, run, user?}`; `run` is a shell command executed inside that
host (as `user` if given, via `su`). Steps run in order and the script stops at the
first failure. `{if:NET}` in `run` is replaced by the name of the host's interface on
network `NET` (for example `ip link set {if:core} down`). `description` is optional on
every fault and is shown by the UI.

### `checks.<name>`

```yaml
checks:
  resolves:
    host: client
    run: dig +short www.example.test
    expect: {stdout: "10.0.0.80"}
```

| Field | Default | Meaning |
| --- | --- | --- |
| `host` | required | Host to run in. |
| `run` | required | Shell command, run with `sh -c` (as `user` if given). `{if:NET}` works as in faults. |
| `user` | root | A user declared on the host. |
| `timeout` | `10` | Seconds before the command is killed (status 124). |
| `expect` | required | At least one of: `status` (exit status, default `0`), and at most one of `stdout` (exact match after trailing newlines are removed), `contains` (substring), `regex` (POSIX extended regex, `grep -E`). |

The script prints the command's standard output (what it observed) and exits 0
only if every expectation holds; a failed expectation also prints the reason on
standard error. Standard error of the command is passed through.

## Annotated example

```yaml
version: 1
name: routed-lan                    # state in /run/lab/routed-lan
networks:
  lan-a: {subnet: 10.0.1.0/24}      # bridge br-lan-a
  lan-b: {subnet: 10.0.2.0/24}
hosts:
  pc-a:
    networks: {lan-a: 10.0.1.10}    # eth0 = 10.0.1.10/24
    gateway: 10.0.1.1               # ip route add default via 10.0.1.1
  router:
    networks: {lan-a: 10.0.1.1, lan-b: 10.0.2.1}   # eth0, eth1
    forwarding: true                # a router
  pc-b:
    networks: {lan-b: 10.0.2.10}
    gateway: 10.0.2.1
faults:
  missing-route: {kind: route-removed, host: pc-a, to: default}
checks:
  reaches-pc-b:
    host: pc-a
    run: ping -c 1 -W 2 10.0.2.10
    expect: {regex: "1 (packets )?received"}
```

The complete examples are in `examples/`: `routed-lan` (router, three fault
kinds), `ssh-jump` (client, jump host and server on two subnets, key
authentication, wrong-key and firewall faults, files with modes and owners), and
`dns-delegation` (private root, authoritative server, recursive resolver and client;
closed world). The ssh-jump keys are generated in the guest by `up.sh`; no key is stored in the repository.

## How a host is realised

For a host `H` (all of this is visible in `up.sh`, commented per host), each host has **five namespaces**:
network, UTS (hostname), IPC, PID and mount. It has no cgroup namespace and no cgroup limits (nothing in
the first courses needs resource control, and cgroups would require a mounted cgroup hierarchy and
delegation in the guest; add it when a Slurm lesson needs it).

1. **Network namespace** `H` (`ip netns add H`, so it also shows in `ip netns list`).
2. **Links.** For each interface a veth pair `v-H-N` (guest side, a port of the network's bridge) and
   `ethN` (inside `H`). Addresses, routes and `ip_forward` are set with `ip -n H` and `ip netns exec H sysctl`.
   `up.sh` then waits for each link to be usable (see Readiness).
3. **UTS, IPC, PID and mount namespaces plus init.**
   `nsenter --net=... -- unshare --uts=F --ipc=F --pid=F --mount=F --fork --kill-child sh -c "$(cat setup.sh)"`
   creates the four namespaces, persists each by bind-mounting it at `/run/lab/<name>/H.{uts,ipc,pid,mnt}`, and
   runs `setup.sh` as PID 1 of the new PID namespace. `setup.sh` (kept in `/run/lab/<name>/H/setup.sh`, readable
   in the output): sets the hostname, mounts a fresh `/proc` (so `ps`, `top`, `/proc/net` and `ss -p` show only this host),
   remounts `/sys` for the host's network namespace (`/sys/class/net`), bind-mounts the files of `/etc/netns/H/`
   (`hosts`, `resolv.conf`) over `/etc` exactly as `ip netns exec` does, bind-mounts the host's private files and
   directories from `/run/lab/<name>/H/fs/...` over their real paths, mounts private 8 MB tmpfs filesystems on `/run`,
   `/var/log` and `/tmp` (own pid files, logs and temporary files; two sshd daemons do not fight over
   `/run/sshd.pid`), and finally `exec`s **tini**, which becomes PID 1.
4. **Services** are started with the catalogue `start` command inside the host (so inside its PID namespace),
   then waited on with `check`.

**Init: tini.** PID 1 must reap orphans (daemons that double-fork, `su`/`ssh` helpers that exit) and handle
signals, or zombies accumulate. `tini` is a 20 KB static program that does exactly that (reaps every adopted
child, forwards signals to its single child), is packaged by Debian, Ubuntu and Alpine and in the Docker image
ecosystem, and needs no configuration. BusyBox `init` would need an inittab per host and drags in
runlevel behaviour; a shell script as PID 1 cannot reliably reap adopted orphans. tini's one child is
`tail -f /dev/null`, which keeps the namespace alive. If tini is not wanted in the image, any program that
reaps children and never exits can replace it by changing the single `exec tini -- ...` line in the compiler.

**Teardown follows from the init.** A PID namespace dies with its init. `down.sh` kills the launcher process
(recorded in `/run/lab/<name>/H/launcher.pid`); `--kill-child` kills the init with it and the kernel kills every other
process of the host. Services therefore get SIGKILL, not a graceful stop; run a service's `stop` first if a lesson
needs a clean shutdown. A safety net then kills anything still found in the host's network namespace.

Hosts share the guest's filesystem except for the mounts above, and the guest kernel, clock and any users that are
not overridden. IPC isolation is on because it is free and keeps SysV shared memory and message queues from leaking between hosts.

### Entering a host

`manifest.json` has, per host, `enter.argv` and `enter.command`:

```
nsenter --net=/run/netns/H --uts=/run/lab/<name>/H.uts --ipc=/run/lab/<name>/H.ipc --pid=/run/lab/<name>/H.pid --mount=/run/lab/<name>/H.mnt --
```

Append the program and its arguments: `<enter.command> ip addr`, or `<enter.command> /bin/sh` for a shell
(`enter.shell`). `nsenter` forks before running the program when it joins a PID namespace, so the command is a
child inside the host (it gets a PID there and `ps` shows it). `argv` is the same thing as an array for
`machine.exec(host, argv)` implementations. Running as a user: append `su -s /bin/sh USER` (or `-c CMD USER`);
`user:` on checks and faults does this. `ip netns exec H cmd` also works but sees only the network namespace and the
`/etc/netns` files, not the private mounts, hostname, `/proc` or `/run`.

### Readiness

Every script returns only when the state it promises exists, waiting on the specific condition with a bounded
timeout (default 10 s, polled every 0.1 s) and failing with `<script>: timed out waiting for <what>` otherwise.
`LAB_TRACE_WAIT=1` makes the scripts report each wait that actually had to poll. Timeouts scale with `LAB_TIMEOUT_SCALE`.

| Script | Waits for |
| --- | --- |
| `up.sh` | each interface: carrier up, its bridge port in state `forwarding`, no IPv6 address `tentative` (duplicate address detection finished); each host: init is PID 1 (`tini`), `/proc` mounted, private mounts in place (`/run/.lab-ready`); each service: its `check` (daemon alive and listening) |
| `link-down` revert | link carrier back, bridge port forwarding, no tentative address; then clears FAILED and INCOMPLETE neighbour (ARP) entries on every host of that network |
| `link-down` apply | the host's interface reports `NO-CARRIER` |
| `service-stopped` apply / revert | the service's `check` to fail / pass |
| `down.sh` | the host's processes to be gone; veths are deleted before their namespace (a namespace's own end is freed asynchronously) |

**Why the neighbour flush.** While a cable is out, a host that tries to reach across it (a failing check, a learner's
`ping`) leaves an INCOMPLETE entry that fails after three unanswered ARP probes, about 3 s later. A
FAILED or still-INCOMPLETE entry answers packets with `Destination Host Unreachable` until it expires, even though the link
is back. Reproduced here: with a failing check, then revert after 0.3 to 0.9 s, the next `reaches-pc-b` failed every
time with exactly that message, and with a 0 or 1.2 s pause it passed. Carrier, bridge forwarding and IPv6 DAD were never the
problem (their waits never had to poll in measured runs); the stale ARP state was, so revert clears it
(`ip neigh flush ... nud failed` and `nud incomplete`) and tests no longer need retries.

Not waited on, because they are synchronous kernel operations: `ip route`, `tc qdisc`, `nft` and file copies. Custom
`apply`/`revert` steps are the author's commands; if one starts something asynchronous, end the step with a
command that waits for it. Delays that belong to the protocol being taught are deliberately not waited out: a resolver
that cached an answer keeps serving it until its TTL expires, so `lame-delegation` does not break
`resolves` immediately.

### Timeouts and `LAB_TIMEOUT_SCALE`

Every timeout in the generated scripts is multiplied by one environment variable, `LAB_TIMEOUT_SCALE`
(a positive integer, default 1; anything else makes the script exit 2). It applies to the readiness waits in
`up.sh` and the fault scripts, the `timeout` of every check (default 10 s), and the safety-net wait in `down.sh`. The
scripts also export it, so commands inside hosts can scale their own timeouts: write
`ssh -o ConnectTimeout=$((5 * LAB_TIMEOUT_SCALE))` or `ping -W $((2 * LAB_TIMEOUT_SCALE))` in a check's `run` (the
examples do). The caller sets it on the machine: `LAB_TIMEOUT_SCALE=4 sh up.sh`, `LAB_TIMEOUT_SCALE=4 sh checks/x.sh`.
The value is not baked into the output, so the golden files and builds are identical for every scale. Use a larger
`timeout:` on checks that do network crypto (the ssh-jump checks use 30).

### Guest account collisions

Scenario users replace the guest's account database inside the host only, never in the guest. If the guest
already has an account with the same name or uid (an image's default user at uid 1000, `daemon`, ...), a silent override
would make `ps`, `ls -l` and `ssh` report the wrong user, so `up.sh` fails with
`host H: user U (uid N) collides with guest account(s): ...` before touching anything for that host. The author
resolves it by choosing another uid or name (the examples use uid 2000), or by setting `replace_guest: true` on the
user, which allows the replacement and prints a `note:` naming the accounts that were replaced. The check runs in `up.sh`
because only the guest knows its accounts; the validator cannot.

### Idempotence and teardown

`up.sh` removes any earlier instance first (by running the `down.sh` next to it), so running it twice, or after a
crashed run, gives the same state. It refuses, before changing anything, to start if a namespace or bridge
with one of its names exists that it does not own (another scenario is up). `down.sh` is safe to run at any
time (it has no `set -e`): it kills each host (above), unmounts the namespace files, deletes veths and namespaces, bridges,
removes `/etc/netns/H`, and removes exactly those directories and placeholder files that `up.sh` created in the shared
filesystem (recorded in `/run/lab/<name>/created`), then `/run/lab/<name>` itself (which includes generated keys).
Mount targets such as `/home/alice` or `/etc/ssh` are created in the guest filesystem (empty) because bind mounts
need them; that is the only trace besides the state directory.

### Interface name limit

Linux interface names are limited to 15 characters. Bridges are `br-<network>`, veths are
`v-<host>-<n>`; if a name would be longer it is cut and ends in `-` and four hex digits of a hash of
the full name (`v-a-very-long-host-name-for-test-0` becomes `v-a-very-l-e76c`), which keeps it
unique and stable. The compiler refuses to build if two names collide. Namespace names
are the full host names (not interfaces, so the limit does not apply). The names actually used are
in the manifest (`bridge`, `veth`).

## manifest.json

```json
{
  "manifest_version": 1,
  "scenario": {"name": "...", "title": null, "description": null, "format_version": 1, "requires": {}},
  "state_dir": "/run/lab/<name>",
  "keys": [{"name": "alice", "type": "ed25519"}],
  "scripts": {"up": "up.sh", "down": "down.sh"},
  "networks": [{"name": "lan", "subnet": "10.0.1.0/24", "bridge": "br-lan", "description": null}],
  "hosts": [{
    "name": "client", "hostname": "client", "namespace": "client", "forwarding": false,
    "interfaces": [{"name": "eth0", "network": "lan", "address": "10.0.1.10", "prefix": 24, "veth": "v-client-0"}],
    "gateway": null, "routes": [], "users": [{"name": "alice", "uid": 1000, "home": "/home/alice", "shell": "/bin/sh"}],
    "services": [{"name": "sshd", "description": "..."}],
    "enter": {"argv": ["nsenter", "--net=...", "--uts=...", "--ipc=...", "--pid=...", "--mount=...", "--"], "command": "nsenter ... --", "shell": ["nsenter", "...", "/bin/sh"]}
  }],
  "faults": [{"name": "...", "description": null, "kind": "custom|link-down|...", "apply": "faults/x.apply.sh", "revert": "faults/x.revert.sh", "hosts": ["server"]}],
  "checks": [{"name": "...", "description": null, "host": "client", "script": "checks/x.sh"}]
}
```

Run state is `"$STATE/up"` (exists after a successful `up.sh`); fault and check scripts exit 2
with a message if it is missing.

## Requirements on the guest image

The scripts use only POSIX `sh` features (checked with `sh -n`, `dash -n` and
shellcheck) and these commands. See the summary list at the end for the kernel.

| Command | Used for | Notes |
| --- | --- | --- |
| `ip` (iproute2) | namespaces, veth, bridge, addresses, routes, `ip netns pids` | `ip -n NS` and `ip link add ... peer name X netns NS` are needed; BusyBox `ip` is not enough. |
| `unshare`, `nsenter`, `setsid` (util-linux >= 2.38) | persistent UTS, IPC, PID and mount namespaces, entering hosts, detaching the launcher | `unshare --uts=FILE --ipc=FILE --pid=FILE --mount=FILE --fork --kill-child` is util-linux only; BusyBox `unshare` is not enough. `nsenter --pid` must be allowed to fork (the default). |
| `tini` | PID 1 of every host | Reaps orphans, handles signals. Debian/Ubuntu/Alpine package `tini`. Needs `tail` (any) as its child. |
| `ss` and `bridge` (iproute2) | service readiness checks (`ss -ltn`, `ss -lnu`), bridge port state | |
| `ssh-keygen` | scenarios with a `keys:` section, and the `sshd` service (`ssh-keygen -A`) | |
| `mount`, `umount` | bind mounts, tmpfs, proc, sysfs, `-o bind` and `-l` | |
| `sh` (POSIX), `hostname`, `sysctl`, `timeout`, `sleep` (fractional seconds preferred; falls back to 1 s), `cp`, `mkdir`, `rmdir`, `chmod`, `chown`, `cat`, `sed`, `awk`, `grep -E`, `printf`, `read`, `kill` | everything else | BusyBox or coreutils both fine. |
| `tc` (iproute2) with `sch_netem` | `netem` faults only | |
| `su` | `user:` on checks and faults only | Used as `su -s /bin/sh -c CMD USER` by root. With util-linux `su` this needs working PAM config for `su`; with BusyBox `su` it just works. |
| `/etc/passwd`, `/etc/group` | hosts that declare users | `/etc/shadow` optional. |

Kernel: network, UTS, IPC, PID and mount namespaces (`CONFIG_NAMESPACES`, `CONFIG_PID_NS`, `CONFIG_IPC_NS`, `CONFIG_UTS_NS`, `CONFIG_NET_NS`), `proc`, `veth`, `bridge`, `tmpfs`, `sysfs` and (for `netem`
faults) `CONFIG_NET_SCH_NETEM`; `nft`/netfilter only if a scenario's own fault commands use
them. Services themselves (`sshd`, `unbound`, `nsd`, `dig`, ...) come from the image and the
catalogue commands.

## Compatibility and versioning

`version` is the scenario format version. This compiler reads version 1 only and
rejects anything else with a clear message. Within version 1, new optional fields may be
added; existing ones keep their meaning. A change that alters the meaning of existing fields
bumps the version. `manifest_version` and the layout of `out/` are versioned separately
(currently 1).

## Known limitations

- IPv4 only; one scenario at a time per guest (names such as `br-lan` and the host names
  are global in the guest).
- `/var/lib` and other state directories are shared unless listed in `private_dirs`; there are no cgroups.
- `down.sh` kills a host's processes with SIGKILL (no graceful service stop).
- `netem` shapes egress of one interface only.
- `link-down` acts on the guest side of the veth, so only the learner's host sees the carrier loss.
- `check` regexes are POSIX ERE (`grep -E`); the validator can only test that they also
  compile as JavaScript regexes.
- Service catalogue paths (`/usr/sbin/sshd`, `nsd`, `unbound`) follow Debian/Ubuntu
  packaging and must be revisited when the guest image's packages are fixed.
