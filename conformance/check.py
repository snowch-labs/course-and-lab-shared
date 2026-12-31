"""Check the conformance rule list against the guidance it quotes.

Run from any directory:

    python3 conformance/check.py                 # check rules.json and the brief
    python3 conformance/check.py --base <rev>    # also check that no rule id was dropped since <rev>
    python3 conformance/check.py --write-brief   # regenerate the list in the reviewer brief

The check uses the Python standard library only. It fails when a rule's quoted
fragment no longer appears in its section, when ids repeat or change form,
when a guidance document is not classified, when a rule checked by a person
in a document enforced by automation gives no reason, or when the brief is stale.

It also guards the list that LC-27 points to, the "What fails" section of the licence check's
README: "What fails" is a heading once, in any form; after its introduction the section holds only
### subheadings, list items and paragraphs, each naming a test that exists; LC-27's text names it;
and with --base, a change to the section needs a new, visible dated entry naming LC-27 in the list
of changes of conformance/README.md, with every dated LC-27 entry of the base unchanged and none
dated earlier, or later than tomorrow (UTC).
"""
import argparse
import datetime
import html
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
# The licensing documents (LC-12). Each of their rules either is automated, naming the script
# that enforces it (and that names the rule's id) and a test that proves it, or gives a reason:
# why a machine cannot check it, and the human step that covers it.
LICENSING = ("docs/licensing-checklist.md", "docs/licence-compliance-and-remediation.md",
             "docs/licensing/source-distribution.md")
# Every list item, table row and bold-led paragraph of these documents must hold a rule's quote,
# so that no rule is written down without an entry here. EXEMPT names the items that are not rules.
# Each maps to the sections that only record evidence or observations, which hold no rules.
COVERED = {
    "docs/licensing-checklist.md": (),
    "docs/licence-compliance-and-remediation.md": (),
    "docs/licensing/source-distribution.md": ("Distribution examples checked on 2026-12-16", "Browser examples"),
}
EXEMPT = ("**Example record.**", "| Nothing beyond the rules above |", "**For private reports**")
MIN_REASON_WORDS = 6
# The owner's decision, for a retired licensing rule: an issue or pull request of this organisation,
# or a heading of the licensing decisions that exists.
DECISION_LINK = re.compile(r"https://github\.com/snowch-labs/[\w.-]+/(?:issues|pull)/[1-9][0-9]*")
DECISION_ANCHOR = re.compile(r"licensing/decisions\.md#([\w-]+)")
DECISIONS = "docs/licensing/decisions.md"
TEST = re.compile(r"^([\w./-]+\.(?:py|cjs|mjs))::(\w+)\.(\w+)$")
INVISIBLE = re.compile(r"[\s\u00ad\u180e\u200b-\u200f\u2028-\u202f\u205f-\u2064\u2066-\u206f\ufeff]+")
ID = re.compile(r"^([A-Z]+)-([1-9][0-9]*)$")
MIN_QUOTE = 20
# The list of failures that LC-27 points to. A change to it is a change to LC-27 (conformance/README.md).
WHAT_FAILS = ("platform/licence-check/README.md", "What fails", "LC-27")
README = "conformance/README.md"
CHANGES = "Changes from the audit:"
TEST_REF = re.compile(r"`([\w./-]+\.(?:py|cjs|mjs)::\w+\.\w+)`")
DATE = re.compile(r"\b20\d\d-\d\d-\d\d\b")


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

    def fail_all(messages):
        errors.extend(messages)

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
        automated = rule.get("check") == "automated"
        expected = RULE_KEYS | ({"script"} if automated else set())
        expected |= {"test"} if automated and ("test" in rule or rule.get("document") in LICENSING) else set()
        expected |= {"reason"} if not automated and ("reason" in rule or rule.get("document") in LICENSING) else set()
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
        if "reason" in rule and not reason_ok(rule["reason"]):
            fail(f"{rid}: reason needs at least {MIN_REASON_WORDS} words: why a machine cannot check it, "
                 "and the human step that covers it")
        if "test" in rule:
            fail_all(test_problems(root, rule))
        if path in LICENSING and automated and rule["script"] == "course":
            fail(f"{rid}: a licensing rule cannot leave its check to the course. Name the script in this "
                 "repository that enforces it, or make it human with a reason")
        elif path in LICENSING and automated and (root / rule["script"]).is_file() and not re.search(
                rf"\b{re.escape(rid)}\b", (root / rule["script"]).read_text(encoding="utf-8")):
            fail(f"{rid}: {rule['script']} does not name {rid}. Say in the script which part enforces it")
        if rule["check"] not in CHECKS:
            fail(f"{rid}: check must be one of {', '.join(CHECKS)}")
        elif rule["check"] == "automated":
            script = rule["script"]
            if script != "course" and not (isinstance(script, str) and (root / script).is_file()):
                fail(f"{rid}: script must be \"course\" or a file in this repository")
    for path in documents:
        if path not in used:
            fail(f"{path} is listed as normative but has no rules")
    # A licensing rule leaves only for a named successor or by the owner's decision (LC-12).
    for rid, reason in retired.items():
        match = ID.match(rid)
        if not match or prefixes.get(match.group(1)) not in LICENSING:
            continue
        licensing_ids = {r.get("id") for r in data["rules"] if r.get("document") in LICENSING}
        successors = set(re.findall(r"\b[A-Z]+-[1-9][0-9]*\b", str(reason))) & (licensing_ids - {rid})
        anchors = DECISION_ANCHOR.findall(str(reason))
        known = heading_anchors(root / DECISIONS) if anchors else set()
        for anchor in anchors:
            if anchor not in known:
                fail(f"retired {rid}: {DECISIONS} has no heading #{anchor}")
        decided = DECISION_LINK.search(str(reason)) or any(a in known for a in anchors)
        if not successors and not decided:
            fail(f"retired {rid}: a licensing rule's retirement must name the licensing rule that replaces it "
                 "or link the owner's decision (a snowch-labs issue or pull request, or a heading of the "
                 "licensing decisions)")
    for path, records in COVERED.items():
        if path in documents:
            quotes = [norm(r["quote"]) for r in data["rules"] if r.get("document") == path and isinstance(r.get("quote"), str)]
            fail_all(skipped_section_problems(path, documents[path], records))
            for item in rule_items(without_sections(documents[path], records)):
                if not any(q and q in item for q in quotes) and not any(norm(x) in item for x in EXEMPT):
                    fail(f"{path}: \"{item[:80]}\" has no rule in rules.json. Add one, with its check or reason (LC-12)")
    return errors


def heading_anchors(path):
    """The anchors GitHub gives the headings of a Markdown file."""
    if not path.is_file():
        return set()
    text = path.read_text(encoding="utf-8")
    return {re.sub(r"[^\w\- ]", "", title.lower()).replace(" ", "-") for _, title, _ in sections(text)}


def reason_ok(reason):
    """A reason has some real words, not only spaces or invisible characters."""
    return isinstance(reason, str) and len(re.findall(r"\w{2,}", INVISIBLE.sub(" ", reason))) >= MIN_REASON_WORDS


def test_ref_problem(root, ref):
    """Why file::Class.method names no test that exists, or None."""
    match = TEST.match(ref)
    if not match:
        return f"{ref} does not look like path/test_file.py::Class.test_name"
    file, cls, method = match.groups()
    if not (root / file).is_file():
        return f"test file {file} does not exist"
    text = (root / file).read_text(encoding="utf-8")
    body = re.search(rf"^class {cls}\b.*?(?=^class |\Z)", text, re.S | re.M)
    if not body or not re.search(rf"^\s+def {method}\(", body.group(0), re.M):
        return f"{file} has no test {cls}.{method}"
    return None


HIDDEN = re.compile(r"<!--.*?(?:-->|\Z)", re.S)
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
HTML_TAG = re.compile(r"</?[A-Za-z][\w-]*(?:\s[^<>]*)?/?>|<[!?]")
CODE_SPAN = re.compile(r"(`+)(?!`).*?(?<!`)\1(?!`)", re.S)


def visible(text):
    """Markdown as a reader sees it rendered, for finding entries: without HTML comments, fenced code
    blocks or lines indented 4 spaces or more (indented code, or text a list cannot hold)."""
    lines, fence = [], None
    for line in HIDDEN.sub("", text).expandtabs(4).splitlines():
        match = FENCE.match(line)
        if fence:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                fence = None
            continue
        if match:
            fence = match.group(1)
            continue
        if len(line) - len(line.lstrip(" ")) >= 4:
            continue
        lines.append(line)
    return "\n".join(lines) + "\n"


def heading_text(raw):
    """A heading's words as a reader sees them: tags dropped, entities decoded, spaces collapsed."""
    text = re.sub(r"[`*_]", "", html.unescape(re.sub(r"<[^>]*>", "", raw)))
    return " ".join(text.split()).casefold()


def what_fails_headings(text):
    """Every heading whose words start with "What fails": ATX (with or without closing #s), setext and
    HTML headings, outside code and comments."""
    text = visible(text)
    found = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        atx = re.match(r"^ {0,3}#{1,6}(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$", line)
        if atx:
            found.append(atx.group(1) or "")
        elif (i + 1 < len(lines) and re.match(r"^ {0,3}(?:=+|-+)[ \t]*$", lines[i + 1]) and line.strip()
              and not LIST_ITEM.match(line) and not re.match(r"^ {0,3}(?:[-=]+|>|#)", line)):
            found.append(line)
    found += [m.group(2) for m in re.finditer(r"<h([1-6])\b[^>]*>(.*?)</h\1\s*>", text, re.S | re.I)]
    want = WHAT_FAILS[1].casefold()
    return [h for h in found if re.match(rf"{re.escape(want)}\b", heading_text(h))]


def what_fails_section(text):
    """The text of the "What fails" section, from its heading to the next heading of its level, or None."""
    match = re.search(rf"^## {re.escape(WHAT_FAILS[1])}[ \t]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return match.group(1) if match else None


LIST_ITEM = re.compile(r"^[ \t]*(?:[-*+]|\d{1,9}[.)])(?:[ \t]+|$)")


def list_items(section):
    """The list items of a section, each with its continuation lines, as single lines with spaces
    collapsed. Any Markdown list marker starts an item (-, *, +, 1. or 1)), nested ones too."""
    items, current = [], None
    for line in section.splitlines():
        if LIST_ITEM.match(line):
            current = [LIST_ITEM.sub("", line)]
            items.append(current)
        elif current is not None and line.startswith("  ") and line.strip():
            current.append(line)
        else:
            current = None
    return [" ".join(" ".join(item).split()) for item in items]


def section_blocks(section):
    """The blocks of the "What fails" section, as (kind, text): "intro" for the paragraphs before the
    first list item or subheading, then "heading", "item", "paragraph", or "other" for anything else
    (a blockquote, a code block, a thematic break or setext underline)."""
    blocks, current, started = [], None, False
    for line in section.splitlines():
        if not line.strip():
            current = None
            continue
        if re.match(r"^ {0,3}#{3,6}[ \t]", line):
            blocks.append(["heading", line])
            current, started = None, True
        elif LIST_ITEM.match(line) and not re.match(r"^ {0,3}(?:[-*_][ \t]*){3,}$", line):
            current = ["item", LIST_ITEM.sub("", line)]
            blocks.append(current)
            started = True
        elif re.match(r"^ {0,3}(?:>|`{3}|~{3}|[-=*_][ \t]*[-=*_][ \t]*[-=*_])", line) or (
                current is None and line.startswith("    ")):
            blocks.append(["other", line])
            current = None
        elif current is not None and (current[0] != "item" or line.startswith("  ")):
            current[1] += " " + line.strip()
        else:
            current = ["paragraph" if started else "intro", line.strip()]
            blocks.append(current)
    return [(kind, " ".join(text.split())) for kind, text in blocks]


def what_fails_problems(root):
    """The list LC-27 points to is one section, whose items and paragraphs each name a test that exists,
    and LC-27 still points to it."""
    path, title, rid = WHAT_FAILS
    file = root / path
    text = file.read_text(encoding="utf-8") if file.is_file() else ""
    section = what_fails_section(text)
    if section is None:
        return [f"{path}: no \"## {title}\" section, the list of failures {rid} points to"]
    errors = []
    headings = what_fails_headings(text)
    if len(headings) > 1:
        errors.append(f"{path}: \"{title}\" is a heading {len(headings)} times. {rid} points to one list, "
                      f"so the heading must appear once")
    blocks = section_blocks(section)
    if not any(kind == "item" for kind, _ in blocks):
        errors.append(f"{path}, {title}: the section lists no failures")
    for kind, block in blocks:
        if HTML_TAG.search(CODE_SPAN.sub("", block)):
            errors.append(f"{path}, {title}: HTML in the list: {block[:80]}. Write it in Markdown")
        if kind == "other":
            errors.append(f"{path}, {title}: after its introduction the list holds only ### subheadings, "
                          f"list items and paragraphs, not this: {block[:80]}")
        if kind not in ("item", "paragraph"):
            continue
        refs = TEST_REF.findall(block)
        if not refs:
            errors.append(f"{path}, {title}: {'an item' if kind == 'item' else 'a paragraph'} names no test: "
                          f"{block[:80]}")
        for ref in refs:
            problem = test_ref_problem(root, ref)
            if problem:
                errors.append(f"{path}, {title}: {problem}")
    errors += rule_points_to_list(root)
    return errors


def rule_points_to_list(root):
    """LC-27's text in rules.json still names the README and its "What fails" list."""
    path, title, rid = WHAT_FAILS
    try:
        rules = json.loads((root / RULES).read_text(encoding="utf-8")).get("rules", [])
    except (OSError, ValueError, AttributeError):
        rules = []
    text = next((r.get("text", "") for r in rules if isinstance(r, dict) and r.get("id") == rid), None)
    if text is None:
        return [f"{RULES}: no rule {rid}, which points to the \"{title}\" list in {path}"]
    if path not in text or f'"{title}"' not in text:
        return [f"{RULES}: {rid}'s text no longer names {path} and \"{title}\". The list it points to "
                f"is guarded only there; move the guard (conformance/check.py WHAT_FAILS) with it"]
    return []


def changes_list(text):
    """The entries of conformance/README.md's list of changes, as a reader sees them: the list after
    CHANGES, up to the next heading, without comments or code."""
    match = re.search(rf"{re.escape(CHANGES)}[ \t]*\n(.*?)(?=^#|\Z)", visible(text), re.S | re.M)
    return list_items(match.group(1)) if match else []


def entry_date(entry):
    """The latest valid date an entry gives, or None."""
    dates = []
    for found in DATE.findall(entry):
        try:
            dates.append(datetime.date.fromisoformat(found))
        except ValueError:
            pass
    return max(dates, default=None)


def dated_entries(text, rid):
    """The entries of the list of changes that name rid and give a date."""
    return [entry for entry in changes_list(text) if re.search(rf"\b{rid}\b", entry) and entry_date(entry)]


def today():
    """Today's date in UTC."""
    return datetime.datetime.now(datetime.timezone.utc).date()


def what_fails_change_problems(root, revision):
    """A change to the list since revision needs a new dated entry naming LC-27 in the list of changes
    of conformance/README.md. Every dated LC-27 entry at revision must still be there unchanged, there
    must be more of them, and each new one must be dated no earlier than the latest at revision and no
    later than tomorrow (UTC)."""
    path, title, rid = WHAT_FAILS
    before = git_show(root, revision, path)
    now = (root / path).read_text(encoding="utf-8") if (root / path).is_file() else ""
    if norm(what_fails_section(before or "") or "") == norm(what_fails_section(now) or ""):
        return []
    readme = root / README
    if not readme.is_file() or not changes_list(readme.read_text(encoding="utf-8")):
        return [f"{README}: no list of changes after \"{CHANGES}\", so the change to the \"{title}\" list "
                f"in {path} cannot be recorded"]
    old = dated_entries(git_show(root, revision, README) or "", rid)
    new = dated_entries(readme.read_text(encoding="utf-8"), rid)
    need = (f"{path}: the \"{title}\" list changed since {revision}. It is {rid}'s list, so the change needs "
            f"the owner's approval and a new dated entry naming {rid} in the list of changes in {README}")
    errors = []
    gone = [entry for entry in old if entry not in new]
    for entry in gone:
        errors.append(f"{README}: a dated {rid} entry at {revision} was changed or removed: {entry[:80]}")
    if len(new) <= len(old):
        errors.append(need)
    latest = max((entry_date(entry) for entry in old), default=None)
    limit = today() + datetime.timedelta(days=1)
    for entry in new:
        if entry in old:
            continue
        if latest and entry_date(entry) < latest:
            errors.append(f"{README}: a new {rid} entry is dated {entry_date(entry)}, before the latest "
                          f"{rid} entry at {revision} ({latest}): {entry[:80]}")
        if entry_date(entry) > limit:
            errors.append(f"{README}: a new {rid} entry is dated {entry_date(entry)}, after tomorrow "
                          f"({limit}, UTC): {entry[:80]}")
    return errors


def git_show(root, revision, path):
    """A file's text at a revision, or None when it does not exist there."""
    result = subprocess.run(["git", "show", f"{revision}:{path}"], cwd=root, capture_output=True, text=True)
    if result.returncode != 0:
        if "does not exist" in result.stderr or "exists on disk, but not in" in result.stderr:
            return None
        raise SystemExit(f"Cannot read {path} at {revision}: {result.stderr.strip()}")
    return result.stdout


def test_problems(root, rule):
    """An automated rule's test must exist: file::Class.method, with that class and method in the file."""
    rid, test = rule.get("id"), rule.get("test")
    if rule.get("check") != "automated":
        return [f"{rid}: only an automated rule names a test"]
    match = TEST.match(test) if isinstance(test, str) else None
    if not match:
        return [f"{rid}: test must look like path/test_file.py::Class.test_name"]
    file, cls, method = match.groups()
    if not (root / file).is_file():
        return [f"{rid}: test file {file} does not exist"]
    text = (root / file).read_text(encoding="utf-8")
    body = re.search(rf"^class {cls}\b.*?(?=^class |\Z)", text, re.S | re.M)
    if not body or not re.search(rf"^\s+def {method}\(", body.group(0), re.M):
        return [f"{rid}: {file} has no test {cls}.{method}"]
    return []


def without_sections(text, titles):
    """The text without the named level-2 sections. A skipped section runs to the next level-2
    (or level-1) heading, so its subsections go with it."""
    kept, skip, fence = [], False, False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
        match = None if fence else re.match(r"^(#{1,2}) (.+?)\s*$", line)
        if match:
            skip = len(match.group(1)) == 2 and match.group(2) in titles
        if not skip:
            kept.append(line)
    return "\n".join(kept)


def skipped_section_problems(path, text, titles):
    """Each skipped title must be exactly one level-2 heading, and no other heading of any level."""
    heads = [(level, title) for level, title, _ in sections(text)]
    problems = []
    for title in titles:
        found = [level for level, t in heads if t == title]
        if found != [2]:
            problems.append(f"{path}: the skipped section \"{title}\" must be exactly one level-2 heading, "
                            f"found {len(found)} heading(s) at levels {found}")
    return problems


def rule_items(text):
    """The list items (- , * or 1. at the start of a line), table body rows and bold-led paragraphs of a
    document, outside code fences. Plain paragraphs are not read: a check cannot tell an obligation from
    an explanation there (https://github.com/snowch-labs/course-and-lab-shared/issues/135)."""
    items, current, fence, row = [], [], False, 0

    def flush():
        if current:
            items.append(" ".join(current))
            current.clear()

    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fence = not fence
            flush()
            continue
        if fence:
            continue
        if line.startswith("|"):
            flush()
            if not re.fullmatch(r"\|[\s:|-]+", line.strip()):
                row += 1
                if row > 1:  # the first row of a table is its header
                    items.append(line)
            continue
        row = 0
        if not line.strip() or line.startswith("#"):
            flush()
        elif re.match(r"(?:[-*]|[0-9]+\.) |\*\*", line):
            flush()
            current.append(line)
        elif current:
            current.append(line)
    flush()
    return [norm(item) for item in items]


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
    # A licensing rule moved out of the licensing documents keeps its check or reason (LC-12).
    why = {entry.get("id"): str(entry.get("reason", "")) for entry in data.get("retired", [])}
    for old in base.get("rules", []):
        rid = old.get("id")
        if old.get("document") not in LICENSING or rid not in why:
            continue
        named = set(re.findall(r"\b[A-Z]+-[1-9][0-9]*\b", why[rid])) - {rid}
        for rule in data.get("rules", []):
            moved = rule.get("id") in named or (
                isinstance(rule.get("quote"), str) and norm(rule["quote"]) == norm(str(old.get("quote", ""))))
            if not moved or rule.get("document") in LICENSING:
                continue
            ok = "test" in rule if rule.get("check") == "automated" else reason_ok(rule.get("reason"))
            if not ok:
                errors.append(f"{rule.get('id')}: it was licensing rule {rid}, so it still needs a test or a "
                              "reason, as in the licensing documents (LC-12)")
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
    errors += what_fails_problems(ROOT)
    if args.base:
        errors += what_fails_change_problems(ROOT, args.base)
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
