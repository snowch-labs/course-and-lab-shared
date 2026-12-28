"""Check the conformance rule list against the guidance it quotes.

Run from any directory:

    python3 conformance/check.py                 # check rules.json and the brief
    python3 conformance/check.py --base <rev>    # also check that no rule id was dropped since <rev>
    python3 conformance/check.py --write-brief   # regenerate the list in the reviewer brief

The check uses the Python standard library only. It fails when a rule's quoted
fragment no longer appears in its section, when ids repeat or change form,
when a guidance document is not classified, when a rule checked by a person
in a document enforced by automation gives no reason, or when the brief is stale.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = "conformance/rules.json"
BRIEF = "docs/conformance-review-brief.md"
START = "<!-- Generated from conformance/rules.json by conformance/check.py --write-brief. Do not edit by hand. -->"
END = "<!-- End of generated list. -->"
CHECKS = ("automated", "browser", "human")
RULE_KEYS = {"id", "document", "section", "quote", "text", "applies_when", "check"}
# Documents whose rules are enforced by automation: a rule checked by a person must give a
# reason, saying why a machine cannot check it and which human step covers it.
AUTOMATED = ("docs/licensing-checklist.md",)
ID = re.compile(r"^([A-Z]+)-([1-9][0-9]*)$")
MIN_QUOTE = 20


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def sections(text):
    """Return (level, title, body) for each Markdown heading outside code fences.

    A body runs to the next heading of the same or a higher level, so it
    includes its subsections.
    """
    lines = text.split("\n")
    heads, fence = [], False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        match = None if fence else re.match(r"^(#{1,6}) (.+?)\s*$", line)
        if match:
            heads.append((i, len(match.group(1)), match.group(2)))
    result = []
    for k, (i, level, title) in enumerate(heads):
        end = len(lines)
        for j, other, _ in heads[k + 1:]:
            if other <= level:
                end = j
                break
        result.append((level, title, "\n".join(lines[i + 1:end])))
    return result


def guidance_files(root):
    return sorted(str(p.relative_to(root)) for p in (root / "docs").rglob("*.md"))


def check(root, data):
    """Return a list of problems with the rule list. An empty list means it passes."""
    errors = []

    def fail(message):
        errors.append(message)

    if not isinstance(data, dict) or data.get("schema") != 1:
        return ["rules.json must be an object with schema 1"]
    for key in ("conditions", "documents", "informative", "retired", "rules"):
        if key not in data:
            fail(f"rules.json has no {key}")
    if errors:
        return errors
    conditions = data["conditions"]
    if not isinstance(conditions, dict) or not all(
            re.fullmatch(r"[a-z0-9-]+", k) and isinstance(v, str) and v for k, v in conditions.items()):
        fail("conditions must map lower-case names to descriptions")
        conditions = {}

    documents, prefixes = {}, {}
    for doc in data["documents"]:
        path, prefix = doc.get("path"), doc.get("prefix")
        if set(doc) != {"path", "prefix", "follow"} or not doc.get("follow"):
            fail(f"document entry {doc} needs exactly path, prefix and follow")
            continue
        if path in documents:
            fail(f"document {path} is listed twice")
        if prefix in prefixes or not re.fullmatch(r"[A-Z]+", prefix or ""):
            fail(f"document {path} has a repeated or invalid prefix {prefix}")
        if not (root / path).is_file():
            fail(f"document {path} does not exist")
            continue
        documents[path] = (root / path).read_text(encoding="utf-8")
        prefixes[prefix] = path

    informative = data["informative"]
    if not isinstance(informative, dict):
        fail("informative must map paths to reasons")
        informative = {}
    for path, reason in informative.items():
        if not (root / path).is_file():
            fail(f"informative document {path} does not exist")
        if path in documents:
            fail(f"{path} is listed as normative and informative")
        if not isinstance(reason, str) or not reason:
            fail(f"informative document {path} needs a reason")
    for path in guidance_files(root):
        if path not in documents and path not in informative:
            fail(f"{path} is not classified. Add it to documents with its rules, or to informative with a reason")

    retired = {}
    for entry in data["retired"]:
        rid = entry.get("id", "")
        if set(entry) != {"id", "reason"} or not ID.match(rid) or not entry.get("reason"):
            fail(f"retired entry {entry} needs a well-formed id and a reason")
        elif rid in retired:
            fail(f"retired id {rid} is listed twice")
        retired[rid] = entry.get("reason")

    seen, used = set(), set()
    for rule in data["rules"]:
        rid = rule.get("id", "?")
        keys = set(rule)
        expected = RULE_KEYS | ({"script"} if rule.get("check") == "automated" else set())
        if rule.get("check") == "human" and "reason" in rule:
            expected |= {"reason"}
        elif rule.get("check") == "human" and rule.get("document") in AUTOMATED:
            fail(f"{rid}: {rule['document']} is enforced by automation, so a rule checked by a person "
                 "needs a reason: why a machine cannot check it, and the human step that covers it")
        if keys != expected:
            fail(f"{rid}: fields must be {sorted(expected)}, found {sorted(keys)}")
            continue
        match = ID.match(rid)
        if not match:
            fail(f"{rid}: id must look like ABC-12")
            continue
        if rid in seen:
            fail(f"{rid}: id is used twice")
        seen.add(rid)
        if rid in retired:
            fail(f"{rid}: id is retired and cannot be used again")
        path = rule["document"]
        if prefixes.get(match.group(1)) != path:
            fail(f"{rid}: prefix {match.group(1)} does not belong to {path}")
        if path not in documents:
            fail(f"{rid}: {path} is not a listed document")
            continue
        used.add(path)
        if not isinstance(rule["text"], str) or not rule["text"].strip():
            fail(f"{rid}: text is empty")
        quote = norm(rule["quote"]) if isinstance(rule["quote"], str) else ""
        if len(quote) < MIN_QUOTE:
            fail(f"{rid}: quote must be at least {MIN_QUOTE} characters")
        bodies = [body for _, title, body in sections(documents[path]) if title == rule["section"]]
        if not bodies:
            fail(f"{rid}: {path} has no heading \"{rule['section']}\"")
        elif quote and not any(quote in norm(body) for body in bodies):
            fail(f"{rid}: \"{rule['quote']}\" is no longer in {path}, section \"{rule['section']}\". "
                 "Update the rule to the new wording, or retire it")
        applies = rule["applies_when"]
        if not isinstance(applies, list) or len(set(applies)) != len(applies):
            fail(f"{rid}: applies_when must be a list without repeats")
        else:
            for name in applies:
                if name not in conditions:
                    fail(f"{rid}: unknown condition {name}")
        if "reason" in rule and (not isinstance(rule["reason"], str) or not rule["reason"].strip()):
            fail(f"{rid}: reason is empty. Say why a machine cannot check it and which human step covers it")
        if rule["check"] not in CHECKS:
            fail(f"{rid}: check must be one of {', '.join(CHECKS)}")
        elif rule["check"] == "automated":
            script = rule["script"]
            if script != "course" and not (isinstance(script, str) and (root / script).is_file()):
                fail(f"{rid}: script must be \"course\" or a file in this repository")
    for path in documents:
        if path not in used:
            fail(f"{path} is listed as normative but has no rules")
    return errors


def check_base(data, base):
    """Fail when an id that existed in the base revision has gone without being retired."""
    errors = []
    current = {rule.get("id") for rule in data.get("rules", [])}
    retired = {entry.get("id") for entry in data.get("retired", [])}
    for rule in base.get("rules", []):
        rid = rule.get("id")
        if rid not in current and rid not in retired:
            errors.append(f"{rid} was removed. Keep ids stable: move a dropped rule to retired with a reason")
    for entry in base.get("retired", []):
        if entry.get("id") not in retired:
            errors.append(f"retired id {entry.get('id')} was removed from retired")
    for rule in base.get("rules", []):
        rid = rule.get("id")
        new = next((r for r in data.get("rules", []) if r.get("id") == rid), None)
        if new and new.get("document") != rule.get("document"):
            errors.append(f"{rid} moved to another document. Retire it and add a new id instead")
    return errors


def ranges(ids):
    """Compress ids of one prefix, in order, into "HC-1 to HC-5, HC-7"."""
    parts, run = [], []
    for rid in sorted(ids, key=lambda r: int(r.split("-")[1])):
        if run and int(rid.split("-")[1]) != int(run[-1].split("-")[1]) + 1:
            parts.append(run)
            run = []
        run.append(rid)
    if run:
        parts.append(run)
    return ", ".join(p[0] if len(p) == 1 else f"{p[0]} to {p[-1]}" for p in parts)


def brief_block(root, data):
    rows = ["| Document | Follow it when | Rule ids | How each rule is checked |",
            "| --- | --- | --- | --- |"]
    for doc in data["documents"]:
        rules = [r for r in data["rules"] if r["document"] == doc["path"]]
        heads = sections((root / doc["path"]).read_text(encoding="utf-8"))
        title = heads[0][1] if heads else doc["path"]
        link = os.path.relpath(root / doc["path"], (root / BRIEF).parent).replace(os.sep, "/")
        counts = ", ".join(f"{sum(r['check'] == c for r in rules)} {c}" for c in CHECKS
                           if any(r["check"] == c for r in rules))
        rows.append(f"| [{title}]({link}) | {doc['follow']} | {ranges(r['id'] for r in rules)} | {counts} |")
    rows += ["", f"{len(data['rules'])} rules in {len(data['documents'])} documents.", "",
             "| Condition | A rule with this condition applies when |", "| --- | --- |"]
    rows += [f"| `{name}` | {text} |" for name, text in data["conditions"].items()]
    return "\n".join([START, ""] + rows + ["", END])


def check_brief(root, data):
    path = root / BRIEF
    if not path.is_file():
        return [f"{BRIEF} is missing"]
    text = path.read_text(encoding="utf-8")
    if START not in text or END not in text:
        return [f"{BRIEF} has lost its generated list markers"]
    current = text[text.index(START):text.index(END) + len(END)]
    if current != brief_block(root, data):
        return [f"{BRIEF} is stale. Run: python3 conformance/check.py --write-brief"]
    return []


def write_brief(root, data):
    path = root / BRIEF
    text = path.read_text(encoding="utf-8")
    start, end = text.index(START), text.index(END) + len(END)
    path.write_text(text[:start] + brief_block(root, data) + text[end:], encoding="utf-8")


def load_base(root, revision):
    result = subprocess.run(["git", "show", f"{revision}:{RULES}"], cwd=root,
                            capture_output=True, text=True)
    if result.returncode != 0:
        if "does not exist" in result.stderr or "exists on disk, but not in" in result.stderr:
            return None
        raise SystemExit(f"Cannot read {RULES} at {revision}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--base", help="a revision whose rule ids must all still exist or be retired")
    parser.add_argument("--write-brief", action="store_true", help="regenerate the list in the reviewer brief")
    args = parser.parse_args(argv)
    data = json.loads((ROOT / RULES).read_text(encoding="utf-8"))
    errors = check(ROOT, data)
    if args.write_brief and not errors:
        write_brief(ROOT, data)
    errors += check_brief(ROOT, data)
    if args.base:
        base = load_base(ROOT, args.base)
        if base is None:
            print(f"{RULES} does not exist at {args.base}; skipping the id stability check")
        else:
            errors += check_base(data, base)
    for error in errors:
        print("error:", error, file=sys.stderr)
    if errors:
        return 1
    print(f"{len(data['rules'])} rules in {len(data['documents'])} documents match the guidance")
    return 0


if __name__ == "__main__":
    sys.exit(main())
