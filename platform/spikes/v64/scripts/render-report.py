#!/usr/bin/env python3
"""Render the spike report: copy the template, replacing markers with text
captured in results/ (so every tool-output block is the captured output).

  <<OUT file.json|command prefix|optional line regex>>   output of a command
  <<RESTORED file.json|command prefix>>                  same, after restore
  <<LINES file|start regex|end regex>>                   lines start..end (inclusive)
  <<GREP file|max|regex>>                                at most max matching lines (once each)
"""
import json, re, sys

BASE = "/home/user/platform-build/v64/"

def load(path):
    with open(BASE + path) as f:
        return f.read()

def command(path, prefix, restored=False, last=False):
    data = json.loads(load(path))
    for c in (reversed if last else list)(data["restored_commands" if restored else "commands"]):
        if c["command"].startswith(prefix):
            return c
    raise SystemExit("no command %r in %s" % (prefix, path))

def strip(text):
    return "\n".join(l.rstrip() for l in text.split("\n"))

def replace(match):
    kind, arg = match.group(1), match.group(2)
    parts = arg.split("|")
    if kind in ("OUT", "RESTORED", "OUTLAST"):
        c = command(parts[0], parts[1], kind == "RESTORED", kind == "OUTLAST")
        out = c["output"]
        if len(parts) > 2:
            pattern = "|".join(parts[2:])
            out = "\n".join(l for l in out.split("\n") if re.search(pattern, l))
        return strip("$ %s\n%s" % (c["command"], out))
    if kind == "LINES":
        lines = load(parts[0]).split("\n")
        start = next(i for i, l in enumerate(lines) if re.search(parts[1], l))
        end = next(i for i in range(start, len(lines)) if re.search(parts[2], lines[i]))
        return strip("\n".join(lines[start:end + 1]))
    if kind == "GREP":
        pattern = "|".join(parts[2:])
        lines = [l for l in load(parts[0]).split("\n") if re.search(pattern, l)]
        seen, unique = set(), []
        for l in lines:
            if l not in seen:
                seen.add(l); unique.append(l)
        return strip("\n".join(unique[:int(parts[1])]))
    raise SystemExit("unknown marker " + kind)

def j(path):
    return json.loads(load(path))

def values():
    v = {}
    for name, path in [("B_PLAIN", "results/browser-plain-4c.json"), ("B_COI", "results/browser-coi-4c.json")]:
        r = j(path)
        v[name + "_LOADED"] = "{:,}".format(r["loaded_ms"])
        v[name + "_BOOT"] = "{:,}".format(r["cold_boot_to_shell_ms"])
        v[name + "_SNAP"] = "{:,} / {:,}".format(r["snapshot_bytes"], r["save_ms"])
        v[name + "_RESTORE"] = "{:,} / {:,}".format(r["restore_to_started_ms"], r["restore_to_first_command_ms"])
        v[name + "_RSS"] = "{:,} (largest process {:,})".format(r["rss_peak"]["total_mib"], r["rss_peak"]["largest_process_mib"])
    v["NODE_PAR_BOOT"] = "{:,}".format(j("results/shipped-node-parallel-4c.json")["cold_boot_to_shell_ms"])
    for name, path in [("P4A", "results/p4a-numa-4c.json"), ("P4B", "results/p4b-sockets-8c.json"), ("P4C", "results/p4c-final-8c.json")]:
        v[name + "_BOOT"] = "{:,}".format(j(path)["cold_boot_to_shell_ms"])
    boot, cmd, snap = [], [], []
    for c in [1, 2, 4, 8]:
        r = j("results/shipped-i440fx-%dc.json" % c)
        boot.append("| {} | {} | {} | {:,} | {} | {} | {} / {} |".format(c, " ".join(str(x) for x in r["loadavg_start"]), r["loaded_ms"],
            r["cold_boot_to_shell_ms"], r["guest_uptime_at_init"], r["wasm_memory_mib"], r["memory_after_boot"]["rss_mib"], r["memory_after_commands"]["rss_mib"]))
        cells = []
        for prefix in ["lscpu", "nproc", "numactl -H", "lstopo", "lspci -tv", "lspci -nn"]:
            x = next(k for k in r["commands"] if k["command"].startswith(prefix))
            cells.append(" / ".join(str(t) for t in [x["ms"]] + x.get("repeat_ms", [])))
        cmd.append("| {} | {} |".format(c, " | ".join(cells)))
        s = r["snapshot"]
        snap.append("| {} | {:,} | {:,} | {:,} | {} | {:,} / {:,} |".format(c, s["raw_bytes"], s["zstd19_bytes"], s["gzip9_bytes"], s["save_ms"],
            s["restore_to_started_ms"], s["restore_to_first_command_ms"]))
    v["BOOT_ROWS"], v["CMD_ROWS"], v["SNAP_ROWS"] = "\n".join(boot), "\n".join(cmd), "\n".join(snap)
    rows = []
    for i in [1, 2, 3]:
        r = j("results/shipped-restore-4c-%d.json" % i)
        rows.append("| {} | {:,} | {:,} | {} |".format(i, r["restore_to_started_ms"], r["restore_to_first_command_ms"], r["memory_after_restore"]["rss_mib"]))
    v["RESTORE_ROWS"] = "\n".join(rows)
    v.update(json.loads(load("report/manual-values.json")))
    return v

template = open(sys.argv[1]).read()
for key, value in values().items():
    template = template.replace("<<" + key + ">>", value)
left = re.findall(r"<<([A-Z_0-9]+)>>", template)
if left:
    raise SystemExit("unfilled: " + ", ".join(left))
text = re.sub(r"<<(OUTLAST|OUT|RESTORED|LINES|GREP) ([^>]+)>>", replace, template)
open(sys.argv[2], "w").write(text)
print("rendered", len(text), "bytes")
