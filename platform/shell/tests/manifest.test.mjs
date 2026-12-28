// manifest.json must be exactly what scripts/manifest.mjs generates from the
// component, with a consistent record for every file.
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { generate } from "../scripts/manifest.mjs";

test("manifest.json is current and every file has a consistent record", async () => {
  const { text, problems } = await generate();
  assert.deepEqual(problems, []);
  const written = await readFile(new URL("../manifest.json", import.meta.url), "utf8");
  assert.ok(text === written, "manifest.json is not current: run node scripts/manifest.mjs and review the diff");
});

test("a third-party file names where it was copied from and its licence, and a new file claims no source", async () => {
  const { recordProblems } = await import("../scripts/manifest.mjs");
  const copied = { kind: "third-party", source: "snowch-labs/network-lab@ec7d5b8:manuals/pages/ip.8.html", sourceSha256: "x", licence: "GPL-2.0-only", how: "Copied." };
  assert.deepEqual(recordProblems("a", copied), []);
  assert.match(recordProblems("a", { ...copied, source: "manuals/pages/ip.8.html" }).join(), /needs its source as owner\/repo@commit:path/);
  assert.match(recordProblems("a", { ...copied, licence: "" }).join(), /needs its licence/);
  assert.match(recordProblems("a", { kind: "new", source: "x" }).join(), /NEW file cannot have a source/);
  assert.match(recordProblems("a", { kind: "copied" }).join(), /kind must be/);
});
