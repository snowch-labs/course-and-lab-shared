// SPDX-License-Identifier: MIT
// rc.4 runs each agent script in its own session on ttyS1. The login shell
// on ttyS0 can signal that process group even while the agent is blocked.
export function bashTools(vm, guest, onReady) {
  let active, line = '';
  vm.add_listener('serial0-output-byte', byte => {
    if (byte === 10) {
      const match = /^terminal-([a-f0-9-]+):([1-9][0-9]{0,6})$/.exec(line);
      if (match && match[1] === active?.id && !active.pid && Number(match[2]) > 1) {
        active.pid = match[2];
        onReady();
      }
      line = '';
    } else if (byte !== 13 && line.length < 100) line += String.fromCharCode(byte);
  });

  return {
    async run(command, input) {
      const id = crypto.randomUUID();
      active = {id};
      // Reset SIGINT inherited from the agent's background job. Announce
      // the group only after the reset, immediately before running user code.
      const quoted = "'" + command.replaceAll("'", "'\\''") + "'";
      const script = `cd /tmp/lab || exit 1
${input === undefined ? '' : 'cat > hello.c || exit 1'}
exec env --default-signal=INT bash -c '
  printf "\\nterminal-${id}:%s\\n" "$$" >/dev/ttyS0
  exec bash -c "$1"
' bash ${quoted}`;
      try {
        const result = await guest.run(script, input);
        return {...result, interrupted: !!active.interrupted};
      } finally { active = undefined; }
    },
    interrupt() {
      if (active?.pid) {
        active.interrupted = true;
        const signal = 'kill -INT -- -' + active.pid + '\n';
        vm.serial_send_bytes(0, new TextEncoder().encode(signal));
      }
    },
    async complete(prefix, command) {
      // Pass text as stdin, never as shell syntax. Only return simple words
      // that can safely be inserted unquoted into a command line.
      const mode = command ? '-c' : '-f';
      const script = `cd /tmp/lab || exit 1
exec bash -c '
  IFS= read -r prefix
  compgen ${mode} -- "$prefix" | while IFS= read -r word; do
    if [[ -d "$word" && "${mode}" == -f ]]; then word+=/; fi
    echo "$word"
  done'`;
      const result = await guest.run(script, prefix + '\n');
      return [...new Set(result.out.split('\n').filter(word =>
        word.startsWith(prefix) && /^[a-zA-Z0-9_./+-]+$/.test(word)))].sort();
    }
  };
}
