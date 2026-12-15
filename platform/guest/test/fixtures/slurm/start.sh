#!/bin/sh
# Start Munge and a single-node Slurm (slurmctld + slurmd) in the guest.
# Expects slurm.conf in /etc/slurm. Does what the Debian packages' postinst
# scripts and service units would: accounts exist in the image; this creates
# the key, the state directories and their owners, then starts the daemons.
set -eu
# Slurm resolves names with getaddrinfo(AI_ADDRCONFIG), which finds no IPv4
# address while only loopback is configured. A lab machine has a network; the
# smoke test gives the guest one address on a dummy interface.
if ! ip -4 addr show scope global | grep -q inet; then
  ip link add lab0 type dummy
  ip addr add 192.168.100.1/24 dev lab0
  ip link set lab0 up
fi
mkdir -p /etc/munge /run/munge /var/lib/munge /var/log/munge
[ -f /etc/munge/munge.key ] || mungekey --create --keyfile=/etc/munge/munge.key
chown -R munge:munge /etc/munge /run/munge /var/lib/munge /var/log/munge
chmod 0700 /etc/munge /var/lib/munge /var/log/munge
chmod 0755 /run/munge
chmod 0400 /etc/munge/munge.key
setpriv --reuid=munge --regid=munge --clear-groups munged
# With IgnoreSystemd (cgroup.conf), slurmd puts slurmstepd's scope under
# system.slice, which systemd would have made: make it, with the controllers
# delegated to it.
mkdir -p /sys/fs/cgroup/system.slice
for c in $(cat /sys/fs/cgroup/cgroup.controllers); do
  echo "+$c" > /sys/fs/cgroup/cgroup.subtree_control
  echo "+$c" > /sys/fs/cgroup/system.slice/cgroup.subtree_control
done
mkdir -p /var/spool/slurmctld /var/spool/slurmd /var/log/slurm
chown slurm:slurm /var/spool/slurmctld /var/log/slurm
slurmctld
slurmd
