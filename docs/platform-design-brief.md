# Lab platform design brief

The [v64 requirement](course-design-guide.md#use-v64-for-browser-guests)
is decided, with one
[exception for a course that teaches another processor](course-design-guide.md#exception-a-course-that-teaches-another-processor).
See the [platform](../platform/README.md) for implemented
components and experiments. The remaining roadmap is a proposal.
Figures marked "target" are proposals to validate in the spikes.

## 1. Purpose

The labs (CUDA Python, PyTorch, GPU Infrastructure, C Linux Systems, Linux
Troubleshooting) each solve "run something real in the browser" in their own
way. Planned courses on DNS, SSH, networking and Slurm need the same thing
again: several real Linux hosts, real services and a real network between
them.

This brief proposes one shared platform that all current and future labs
build on, so that:

- learners use the real software for the concept being taught;
- a new course is mostly content plus a scenario description, not new
  infrastructure;
- improvements (speed, accessibility, offline, mobile) reach every lab.

## 2. Principles

1. **Real where the concept lives.** If a lesson teaches DNS resolution, the
   resolver, the authoritative server, the client tool and the packets are
   real. Things outside the lesson's concept may be simplified.
2. **Emulate low, run real software above.** Emulate hardware or the kernel
   boundary; never generate a tool's output from templates or recordings.
3. **Three tiers, in order of preference.**
   1. Real tool on real (emulated) system state.
   2. Faithful implementation of a closed or hardware-bound tool, as a real
      program that reads a simulated device.
   3. Analytic model inside a simulated device, labelled "modelled".
4. **Free experimentation.** Any command, flag or pipeline that would work on
   a real system works here. Lessons set goals; they do not script steps.
5. **Faults are real.** Break things the way they break in practice (a link
   down, a daemon stopped, a bad config, a missing key), and let the learner
   diagnose with the real tools.
6. **State is observable from one place.** Diagrams, checks and explanations
   read the live system, not a parallel description of it.
7. **Honest labelling.** Each lesson states what is real software, what is a
   lab implementation, and what is modelled.
8. **Works on a phone, offline, by keyboard and screen reader.**
9. **The emulator is replaceable.** No lesson or course depends on a
   particular emulator.

## 3. What the courses need

| Course | Hosts | Real software | Typical faults | Special needs |
|---|---|---|---|---|
| SSH | client, server, jump host | OpenSSH client and server, `ssh-keygen`, agent | wrong key, bad permissions, host key change, blocked port | users and home directories |
| DNS | client, recursive resolver, authoritative servers, a private root | BIND or Unbound and NSD, `dig`, `resolvectl` or `resolv.conf` | wrong record, expired or stale cache, lame delegation, unreachable server | closed-world DNS tree, controllable time for TTLs |
| Networking | hosts, routers, bridges | `ip`, `ss`, `ping`, `traceroute`, `tcpdump`, `nft`, `tc` | link down, wrong route, MTU mismatch, firewall rule, loss and latency | multiple subnets, packet capture |
| Slurm | login, controller, compute nodes | `slurmctld`, `slurmd`, `munge`, client commands | node down or drained, bad config, auth failure | accounting optional |
| Linux troubleshooting, C systems | one host | standard userland, compiler, debugger | full disk, runaway process, bad permissions | toolchain in the image |
| GPU infrastructure | cluster as for Slurm | all of the above plus GPU tools | Xid, lost GPU, driver mismatch, fabric fault | simulated GPU device, multi-socket and NUMA layout |
| CUDA Python, PyTorch | one host or none | Python runtime, GPU simulator | out of memory, wrong device | GPU simulator |

The common requirement is several hosts on a real network stack. Only the
GPU course needs unusual hardware.

## 4. Architecture

Six layers. Each has one job and a narrow interface to the next.

### 4.1 Machine layer

A Linux guest running in the browser, behind a small interface so the
emulator can change without lessons changing.

Interface (illustrative):

```
boot(image, options) -> machine
machine.exec(host, argv, {stdin, env}) -> {stdout, stderr, status}
machine.openTerminal(host) -> pty stream
machine.readFile(host, path) / writeFile(host, path, data)
machine.snapshot() -> id      machine.restore(id)
machine.on(event, handler)    machine.shutdown()
```

Design points:

- **Linux emulator.** Pin the [shared v64 revision](../platform/README.md#lab-migration)
  for every browser Linux guest. Scenarios can request x86-64, CPUs and
  memory. Select the [machine and disks](../platform/guest/README.md) accordingly.
- **Boot from a snapshot.** Ship a saved machine state so a lesson is usable
  in seconds, not after a full boot.
- **Layered images.** A small base image plus per-course layers fetched on
  demand, so the DNS lab does not download a compiler and the C lab does not
  download BIND. Layers are content-addressed and cached once for all labs
  served from the same origin.
- **Host file bridge.** A way to pass lesson files into the guest and read
  results out, which the current labs already do in a limited form.
- **Controllable clock** for lessons that depend on time, such as DNS TTLs
  and certificate or key expiry.

### 4.2 Topology layer

Turns a declarative scenario into running hosts and networks.

- **One guest, many hosts by default.** Each "host" is a set of Linux
  namespaces (network, hostname, mount, process) inside the single guest,
  joined by virtual Ethernet pairs and bridges. Packets, routing, firewalls
  and daemons are all real, at the cost of one boot.
- **Separate guests only when needed**, for example when a lesson is about
  kernels, boot, or different hardware per host. The scenario format is the
  same either way.
- **Closed world.** Scenarios have no outside network access by default. A
  DNS scenario brings its own root and top-level servers. This keeps labs
  deterministic, private and offline.

Scenario sketch:

```yaml
name: dns-delegation
requires: {arch: any, cpus: 1}
networks:
  lan:  {subnet: 10.0.1.0/24}
  core: {subnet: 10.0.0.0/24}
hosts:
  client:
    networks: {lan: 10.0.1.10}
    resolver: 10.0.1.53
  resolver:
    networks: {lan: 10.0.1.53, core: 10.0.0.53}
    services: [unbound]
    files: {/etc/unbound/unbound.conf: files/unbound.conf}
  root-ns:
    networks: {core: 10.0.0.1}
    services: [nsd]
    files: {/etc/nsd/zones/root.zone: files/root.zone}
  example-ns:
    networks: {core: 10.0.0.20}
    services: [nsd]
    files: {/etc/nsd/zones/example.zone: files/example.zone}
faults:
  lame-delegation:
    apply:  [{host: example-ns, run: "rc-service nsd stop"}]
    revert: [{host: example-ns, run: "rc-service nsd start"}]
  slow-link:
    apply:  [{host: resolver, run: "tc qdisc add dev core root netem delay 400ms"}]
    revert: [{host: resolver, run: "tc qdisc del dev core root"}]
checks:
  resolves:
    host: client
    run: "dig +short www.example.test"
    expect: {stdout: "10.0.2.80"}
```

### 4.3 Software catalogue

- A maintained list of packages and services per layer, with versions and
  licences, built reproducibly in continuous integration.
- One init system and one distribution across labs unless a course teaches a
  different one. The choice affects size and which service-management and
  logging commands learners see; decide it once (section 8).
- Each service has a small descriptor: how to start, stop and check it, its
  config paths and its log location. Faults and checks use the descriptor.

### 4.4 Device plug-ins

For hardware that cannot be emulated by the machine layer.

- A plug-in presents a driver-shaped surface inside the guest (device nodes,
  proc or sys entries, a client library) and holds its state outside the
  guest in the simulator.
- Tools in the guest are real programs that read that surface.
- Use the separate [GPU simulator runtime](https://github.com/snowch-labs/gpu-simulator-runtime)
  for simulated execution. Verify inventory and scheduler integration
  separately before promising an NVML-compatible interface.
- The same mechanism can serve later needs, such as a simulated RDMA fabric.

### 4.5 Lesson runtime

What the learner sees and what authors compose lessons from.

- **Terminals.** A real terminal per host, with tabs or a host switcher,
  history, completion from the real shell, copy, and tap-to-insert for
  suggested commands. Usable at phone width.
- **Probes.** Named read-only queries against the live system (for example
  "routes on router-1", "GPUs visible in job 3") used by diagrams, checks and
  explanations, so they all describe the same reality.
- **Diagrams from probes.** Topology, data path and state diagrams render
  from probe results and update when the system changes.
- **Checks.** A lesson goal is verified by probing real state, not by
  matching the learner's command text. Several routes to the goal pass.
- **Faults.** Applied and reverted through the scenario's fault definitions;
  the learner can also break things by hand.
- **Checkpoints and reset.** Return to the lesson's start state, or to a
  saved point, without a reboot.
- **Explanation component.** Field guides, flag breakdowns and reading
  questions for command output, from one shared data source.
- **Evidence export.** The learner's commands and output can be saved for a
  report.

### 4.6 Authoring and verification

- A lesson is content plus a scenario reference, goals, checks and
  explanation entries. No lesson contains emulator code.
- **Headless scenario tests.** Every scenario boots in continuous
  integration; every check passes on the reference solution and fails on the
  start state; every fault applies and reverts cleanly.
- **Build checks** from the shared guide (terms introduced before use, the
  inline-code rule, explanation coverage for listed commands).
- **Budgets enforced in the build:** image size, boot time, memory.

### 4.7 Delivery

- Static hosting, with all labs on one origin so cached images are shared.
- Offline copy per lab, downloading only the layers that lab needs.
- If a backend needs threads, cross-origin isolation must be arranged on
  static hosting and reconciled with the offline service worker.
- Clear loading states and a text-only fallback explanation when a device
  cannot run the guest.

## 5. What stays modelled

- Performance at data-centre scale: bandwidth, latency, throughput.
- Physical behaviour: power, temperature, hardware failure mechanisms.
- Hardware the emulator cannot present, until a backend supports it.

These live in device plug-ins and are labelled wherever they surface.

## 6. Non-goals

- Running arbitrary user-supplied images or untrusted workloads.
- Access to the public internet from the guest.
- Matching the performance of real hardware.
- Writing a new CPU emulator.
- A server-side component. Everything runs in the learner's browser.

## 7. Risks and targets

| Risk | Why it matters | Mitigation | Target to validate |
|---|---|---|---|
| Boot time | Every lesson pays it | Boot from snapshot; keep one guest across lessons | Usable in under 5 s on a mid-range phone after first load |
| Download size | Mobile data, offline storage | Layered images, shared cache | Base under 30 MB compressed; a typical lab under 80 MB in total |
| Memory | Phones kill heavy tabs | One guest with namespaces; cap guest memory | Under 300 MB for a four-host scenario |
| Emulator speed | Daemons and compilers feel slow | Prebuilt software, small images, snapshot after services start | Common commands respond in under 1 s |
| 32-bit software availability | Distributions are reducing 32-bit x86 support | Build Debian amd64 for v64 | Guest checks report x86_64 |
| Namespace support in the guest kernel | The whole topology layer depends on it | Custom kernel configuration; verify in the first spike | Four hosts with routing, firewall and traffic shaping |
| Maintenance of images | Security and drift | Reproducible builds, pinned versions, scheduled rebuilds | Rebuild is one command |
| Fidelity gaps | Learners meet differences on real systems | Label what is real; native labs for the rest | Every lesson has a "real versus lab" note |

## 8. Decisions needed

1. **Browser support** and the minimum device budget for v64.
2. **Distribution and init system** for the base image: smallest footprint
   versus the service and logging tools learners will meet at work.
3. **Namespaces versus multiple guests** as the default (this brief proposes
   namespaces).
4. **Where the platform lives:** in the shared repository beside the guide,
   or in its own repository that labs depend on by version.
5. **Scenario format** details and its versioning.
6. **How existing labs migrate**, and in what order.

## 9. Roadmap

These phases describe feature development. Follow the [lab migration order](../platform/README.md#lab-migration) when adopting those features in existing labs.

**Phase 0: spikes (decide, do not build).**
- Namespaces, virtual links, routing, firewall and traffic shaping inside the
  current guest.
- Snapshot boot time, image size and memory on a phone and a laptop.
- Measure v64 boot, restore, multiple CPUs and custom devices.
- Exit: section 8 decisions recorded with measurements.

**Phase 1: platform core and an SSH pilot lab.**
- Machine and topology layers, terminals, probes, checks, reset.
- A short SSH course on three hosts.
- Exit: the pilot meets the section 7 targets and passes the shared guide's
  review.

**Phase 2: DNS and networking.**
- Closed-world DNS tree, controllable clock, packet capture, fault library.
- Exit: both courses built from scenarios with no new platform code beyond
  planned features.

**Phase 3: Slurm, and the GPU lab's cluster lessons.**
- Real scheduler daemons across namespace hosts.
- GPU lab lessons on nodes, jobs and placement moved onto the platform.
- Exit: the GPU lab's rendered Slurm commands are retired.

**Phase 4: device plug-ins on v64.**
- GPU plug-in with an NVML-compatible surface; lab GPU tools as real clients.
- Node-structure lessons on the v64 GPU server with sockets, NUMA and a PCIe tree.
- Exit: no lesson in any lab produces command output from a template.

**Phase 5: migrate remaining labs** and retire per-lab infrastructure.

## 10. Governance

- The shared guide states the principles and the review standard; the
  platform implements them.
- The platform is versioned. Labs pin a version and upgrade deliberately.
- The scenario format has a version and a compatibility policy.
- New platform features are driven by a course that needs them, not built
  speculatively.

## 11. Measures of success

- A new course of ten lessons needs no new infrastructure code.
- Every command shown in any lab is real, a faithful client of a simulated
  device, or labelled modelled.
- A learner can leave the suggested path, try something else, and get the
  behaviour a real system would give.
- First interaction within the boot-time target on a mid-range phone.
- One fix to the terminal, diagrams or accessibility reaches every lab.
