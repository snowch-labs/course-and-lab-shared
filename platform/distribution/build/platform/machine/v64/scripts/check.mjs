// Check a build (./build.sh WORKDIR) against manifest.json; exit 1 on any drift.
//
//   node scripts/check.mjs WORKDIR
//
// Checks: the patch files are the ones manifest.json lists (no more, no fewer);
// WORKDIR/v64 is the pinned v64 commit with exactly those patches on top and no
// other change; the outputs in WORKDIR/out have the pinned sha256s; the
// toolchain the build recorded (WORKDIR/out/toolchain.txt) is the pinned one.
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { readFile, readdir } from "node:fs/promises";
import { join, resolve } from "node:path";

const workArg = process.argv[2];
if (!workArg) {
  console.error("usage: node scripts/check.mjs WORKDIR");
  process.exit(2);
}
const work = resolve(workArg);
const here = new URL("..", import.meta.url);
const manifest = JSON.parse(await readFile(new URL("manifest.json", here), "utf8"));
const sha256 = (bytes) => createHash("sha256").update(bytes).digest("hex");
const git = (...args) => execFileSync("git", ["-C", join(work, "v64"), ...args], { encoding: "utf8" }).trim();
const checks = [];

// patches
const patchDir = new URL("patches/", here);
const files = (await readdir(patchDir)).filter((name) => name.endsWith(".patch")).sort();
const pinned = Object.keys(manifest.patches).sort();
checks.push(["patch files", pinned.join(" "), files.join(" ")]);
for (const name of files) {
  checks.push([`patch ${name}`, manifest.patches[name] ?? "(not in manifest.json)", sha256(await readFile(new URL(name, patchDir)))]);
}

// the checkout
const count = pinned.length;
checks.push(["v64 commit under the patches", manifest.upstream.commit, git("rev-parse", `HEAD~${count}`)]);
checks.push(["commits on top of v64", String(count), git("rev-list", "--count", `${manifest.upstream.commit}..HEAD`)]);
const subjects = git("log", "--reverse", "--format=%s", `${manifest.upstream.commit}..HEAD`).split("\n");
for (const [i, name] of pinned.entries()) {
  // git format-patch names: NNNN-<subject, sanitized>.patch
  const subject = (await readFile(new URL(name, patchDir), "utf8")).match(/^Subject: \[PATCH[^\]]*\] (.*(?:\n .*)*)/m)[1].replace(/\n /g, " ");
  checks.push([`commit ${i + 1} subject`, subject, subjects[i] ?? "(missing)"]);
}
checks.push(["tracked files changed after the patches", "", git("status", "--porcelain", "--untracked-files=no")]);

// outputs
for (const [name, want] of Object.entries(manifest.outputs)) {
  let have;
  try { have = sha256(await readFile(join(work, "out", name))); } catch { have = "(missing)"; }
  checks.push([`output ${name}`, want.sha256, have]);
}
for (const [name, want] of Object.entries(manifest.firmware)) {
  checks.push([`firmware ${name} (v64's committed binary)`, want.sha256, sha256(await readFile(join(work, "v64", "bios", name)))]);
}

// toolchain the build recorded
const recorded = (await readFile(join(work, "out", "toolchain.txt"), "utf8")).split("\n");
const line = (prefix) => recorded.find((l) => l.startsWith(prefix)) ?? "(missing)";
const tc = manifest.toolchain;
checks.push(["node", `node v${tc.node.version}`, line("node ")]);
checks.push(["rustc version", tc.rust.version, line("rustc ").split(" ")[1]]);
checks.push(["clang", tc.clang.version, line("Ubuntu clang") === "(missing)" ? line("clang") : line("Ubuntu clang")]);
checks.push(["java major version", String(tc.java.major), (line("openjdk").match(/"(\d+)\./) ?? [])[1] ?? "(missing)"]);

let failed = false;
for (const [label, expected, actual] of checks) {
  const ok = expected === actual;
  failed ||= !ok;
  console.log(`${ok ? "match   " : "MISMATCH"}  ${label}: ${actual || "(none)"}${ok ? "" : ` (expected ${expected || "(none)"})`}`);
}
process.exit(failed ? 1 : 0);
