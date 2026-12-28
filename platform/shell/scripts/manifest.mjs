// Generate or check manifest.json.
//
//   node scripts/manifest.mjs            rewrite manifest.json
//   node scripts/manifest.mjs --check    exit 1 unless manifest.json is current
//   node scripts/manifest.mjs --audit-sources COMMIT_CLONE [MAIN_CLONE]
//
// manifest.json is both the input and the output. Each file's record (its
// source path in cuda-python-lab, the source's sha256 at extractedFrom.commit,
// whether it is identical at extractedFrom.main, and how the file was made) is
// edited by hand. This script recomputes what is derived from the component's
// own files: each file's sha256 and whether it is identical to its source. It
// stops on a file without a record, a record without a file, a source without
// a sourceSha256, and a NEW file (kind "new") that claims a source.
//
// A THIRD-PARTY file (kind "third-party") is someone else's work copied in
// unchanged, such as a manual page in a test fixture. Its source names the
// repository, commit and path it was copied from ("owner/repo@commit:path"), its
// sourceSha256 is that file's, and licence is its SPDX expression. It is not part
// of the extraction, so --audit-sources leaves it out.
//
// --audit-sources rereads each source with git show, at extractedFrom.commit
// in COMMIT_CLONE and at extractedFrom.main in MAIN_CLONE (default: the same
// clone), and reports any recorded sourceSha256 or identicalAtMainHead that
// does not match. Two clones are allowed because the extraction commit is on
// a branch that a clone of main does not contain.
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { readFile, readdir, writeFile } from "node:fs/promises";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

export const root = fileURLToPath(new URL("..", import.meta.url));
const sha256 = (bytes) => createHash("sha256").update(bytes).digest("hex");
const skipped = new Set(["manifest.json", "node_modules", ".git"]);
const kinds = new Set(["extracted", "new", "third-party"]);
const copiedFrom = /^[\w.-]+\/[\w.-]+@[0-9a-f]{7,40}:[^\s]+$/;

async function componentFiles(dir = root) {
  const found = [];
  for (const entry of await readdir(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (dir === root && skipped.has(entry.name)) continue;
    if (entry.isDirectory()) found.push(...await componentFiles(path));
    else found.push(relative(root, path).split("\\").join("/"));
  }
  return found.sort((a, b) => Buffer.compare(Buffer.from(a), Buffer.from(b)));
}

// What is wrong with one file's record, as messages.
export function recordProblems(path, record) {
  const problems = [];
  if (!kinds.has(record.kind)) problems.push(`${path}: kind must be "extracted", "new" or "third-party"`);
  if (record.kind === "third-party" && !copiedFrom.test(record.source ?? "")) problems.push(`${path}: a third-party file needs its source as owner/repo@commit:path`);
  if (record.kind === "third-party" && (typeof record.licence !== "string" || !record.licence)) problems.push(`${path}: a third-party file needs its licence`);
  if (record.kind === "new" && record.source) problems.push(`${path}: a NEW file cannot have a source`);
  if (record.kind === "extracted" && !record.source) problems.push(`${path}: an extracted file needs a source`);
  return problems;
}

// Returns {text, current, problems}: the manifest as it should be, the
// manifest as written (normalised), and contradictions in the records.
export async function generate() {
  const current = JSON.parse(await readFile(join(root, "manifest.json"), "utf8"));
  const problems = [];
  const files = {};
  const paths = await componentFiles();
  for (const path of paths) {
    const record = current.files[path];
    if (!record) {
      problems.push(`${path}: no record in manifest.json files (add {"kind": ..., "source": ..., "how": ...})`);
      continue;
    }
    problems.push(...recordProblems(path, record));
    const entry = { kind: record.kind, source: record.source ?? null, sha256: sha256(await readFile(join(root, path))) };
    if (entry.source) {
      if (!record.sourceSha256) problems.push(`${path}: has a source but no sourceSha256`);
      entry.sourceSha256 = record.sourceSha256;
      entry.identicalToSource = entry.sha256 === record.sourceSha256;
      if (record.kind === "third-party") {
        entry.licence = record.licence;
        if (!entry.identicalToSource) problems.push(`${path}: a third-party file must be copied unchanged`);
      } else entry.identicalAtMainHead = record.identicalAtMainHead;
    }
    entry.how = record.how;
    if (typeof entry.how !== "string" || !entry.how) problems.push(`${path}: no "how"`);
    files[path] = entry;
  }
  for (const path of Object.keys(current.files)) {
    if (!paths.includes(path)) problems.push(`${path}: recorded in manifest.json files but not in the component`);
  }
  const next = { ...current, files };
  return { text: JSON.stringify(next, null, 2) + "\n", current: JSON.stringify(current, null, 2) + "\n", problems };
}

async function auditSources(commitClone, mainClone = commitClone) {
  const manifest = JSON.parse(await readFile(join(root, "manifest.json"), "utf8"));
  const { commit, main } = manifest.extractedFrom;
  const show = (clone, revision, path) => {
    try { return execFileSync("git", ["-C", clone, "show", `${revision}:${path}`], { maxBuffer: 1 << 28, stdio: ["ignore", "pipe", "ignore"] }); }
    catch { return null; }
  };
  for (const [clone, revision] of [[commitClone, commit], [mainClone, main]]) {
    try { execFileSync("git", ["-C", clone, "cat-file", "-e", `${revision}^{commit}`], { stdio: "ignore" }); }
    catch {
      console.log(`${clone} does not contain ${revision}; fetch it first (git -C ${clone} fetch origin ${revision}).`);
      return false;
    }
  }
  let failed = false, count = 0;
  for (const [path, record] of Object.entries(manifest.files)) {
    if (!record.source || record.kind === "third-party") continue;
    count++;
    const atCommit = show(commitClone, commit, record.source), atMain = show(mainClone, main, record.source);
    const sourceSha256 = atCommit && sha256(atCommit);
    const identicalAtMainHead = Boolean(atMain) && sha256(atMain) === sourceSha256;
    const ok = sourceSha256 === record.sourceSha256 && identicalAtMainHead === record.identicalAtMainHead;
    failed ||= !ok;
    if (!ok) console.log(`MISMATCH  ${path}: ${record.source} at ${commit.slice(0, 7)} is ${sourceSha256}, identical at ${main.slice(0, 7)}: ${identicalAtMainHead}`);
  }
  console.log(failed ? "Source records do not match the clones." : `All ${count} source records match (${commit.slice(0, 7)} in ${commitClone}, ${main.slice(0, 7)} in ${mainClone}).`);
  return !failed;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const [mode, ...rest] = process.argv.slice(2);
  if (mode === "--audit-sources") {
    if (!rest.length || rest.length > 2) { console.error("usage: node scripts/manifest.mjs --audit-sources COMMIT_CLONE [MAIN_CLONE]"); process.exit(2); }
    process.exit(await auditSources(...rest) ? 0 : 1);
  }
  const { text, current, problems } = await generate();
  for (const problem of problems) console.error(`error: ${problem}`);
  if (problems.length) process.exit(1);
  const written = await readFile(join(root, "manifest.json"), "utf8");
  if (mode === "--check") {
    if (text !== written || current !== written) {
      console.error("manifest.json is not current: run node scripts/manifest.mjs and review the diff.");
      process.exit(1);
    }
    console.log("manifest.json is current.");
  } else if (mode === undefined) {
    if (text === written) console.log("manifest.json is already current.");
    else { await writeFile(join(root, "manifest.json"), text); console.log("Wrote manifest.json."); }
  } else {
    console.error("usage: node scripts/manifest.mjs [--check | --audit-sources COMMIT_CLONE [MAIN_CLONE]]");
    process.exit(2);
  }
}
