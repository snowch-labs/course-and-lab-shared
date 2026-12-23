"""List learner sentences with a word that may point outside its sentence.

    python3 wording.py --accepted wording-accepted.json --skip site/shell site

Give it the built site: folders, or HTML, JavaScript and JSON files. It reads
page text, templates, labels, data blocks and the text strings in scripts, so
hints and results count too.

It lists a sentence with "them", "they", "their", "these" or "those" when it
finds nothing in the plural before the word, and a link whose words mean
nothing alone. It does not list "it" or "this" in a sentence: in the two
courses it was tried on, most of those were clear from the sentence before.

It exits 1 when a sentence it lists is not in the accepted file, or when an
accepted sentence is no longer in the course. A course answers a listed
sentence by rewording it, or by writing in the accepted file what the word
means there. Each entry holds the sentence and the one before it, so a change
to either brings the sentence back.

The script cannot judge wording. It makes sure that somebody looked at the
sentences it lists. It misses some vague words, and a review still reads
every sentence. It uses the Python standard library only.
"""
import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

SUFFIXES = (".html", ".mjs", ".js", ".json")
ENTRY = {"sentence", "before", "means"}
BLOCK = set("""address article aside blockquote body button caption dd details div dl dt fieldset figcaption
figure footer form h1 h2 h3 h4 h5 h6 header hr html label legend li main nav ol option p pre section summary
table tbody td template textarea tfoot th thead title tr ul br""".split())
SKIP = {"script", "style", "pre", "textarea", "svg"}
VOID = set("area base br col embed hr img input link meta source track wbr".split())
LINK = "(the words of a link)"
ATTRIBUTES = ("alt", "aria-label", "placeholder", "title")

MANY = {"them", "they", "their", "theirs", "these", "those"}
ONE = {"it", "its", "this", "that"}
# Before a noun, as in "these lines", the word points nowhere else. Before one
# of these words, or a mark, it stands alone.
ALONE = set("""is are was were be been has have had does do did can could will would shall should may might must
mean means show shows make makes give gives work works keep keeps let lets take takes tell tells need needs say
says go goes come comes hold holds stay stays stop stops start starts end ends print prints use uses add adds
and or but so if when while because as at in on of to for from by with without instead again too also only not
never always now then there here before after until""".split())
VAGUE_LINK = re.compile(r"(?:(?:click|see|read|learn|find out) )?(?:here|this|this page|this lesson|this link|more|"
                        r"more information|more details|details|link)\.?", re.I)
WORD = re.compile(r"`[^`]*`|[A-Za-z][A-Za-z'’-]*|\d[\d.,]*\d|\d|[^\sA-Za-z\d]")
# A word that ends in s is taken for things in the plural when one of these
# stands up to three words before it, or a mark or one of FOLLOW after it.
COUNT = set("""the your some all many few several most two three four five six seven eight nine ten both no any other
more such our""".split())
FOLLOW = set("and or of in on for from with to that are were have before after into inside , . : ; ) ?".split())
NOT_THINGS = set("""is was has does as its this us thus yes less always perhaps sometimes unless across towards
process class address bus status pass access prints means shows makes gives happens works keeps lets takes tells
stops starts ends runs holds adds reads writes says needs uses goes comes looks calls contains builds stays
returns points jumps clears counts stores belongs""".split())
# Straight before one of these a word that ends in s is a verb: "moves them".
OBJECT = set("the a an it them this these those you".split())
DETERMINER = set("a an the each every one another any no some your my our which what".split())


def squeeze(text):
    return re.sub(r"\s+", " ", text).strip()


class Page(HTMLParser):
    """Collect (kind, text) for each block, link and spoken attribute of a page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.found, self.buffer, self.link, self.skip, self.code, self.data = [], [], None, [], 0, None

    def flush(self):
        text = squeeze("".join(self.buffer))
        self.buffer = []
        if text:
            self.found.append(("text", text))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for name in ATTRIBUTES:
            if attrs.get(name):
                self.found.append(("text", squeeze(attrs[name])))
        if tag in BLOCK:
            self.flush()
        if tag in SKIP:
            self.skip.append(tag)
            if tag == "script" and "json" in (attrs.get("type") or ""):
                self.data = []
        elif self.skip:
            return
        elif tag == "code":
            self.code += 1
            self.add("`")
        elif tag == "a":
            if self.buffer and self.buffer[-1][-1:].isalnum():
                self.buffer.append(" ")
            self.link = []

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
                if self.data is not None:
                    try:
                        self.found += from_json(json.loads("".join(self.data)))
                    except ValueError:
                        pass
                    self.data = None
        elif tag == "code" and self.code:
            self.code -= 1
            self.add("`")
        elif tag == "a" and self.link is not None:
            text = squeeze("".join(self.link))
            if text:
                self.found.append(("link", text))
            self.link = None
        if tag in BLOCK:
            self.flush()

    def add(self, text):
        self.buffer.append(text)
        if self.link is not None:
            self.link.append(text)

    def handle_data(self, data):
        if self.data is not None:
            self.data.append(data)
        elif not self.skip:
            self.add(data)


def from_html(text):
    page = Page()
    page.feed(text)
    page.close()
    page.flush()
    return page.found


def from_string(text):
    """A string of a script or data file, which may hold HTML."""
    if re.search(r"</?[a-z][^>]*>", text):
        return from_html(text)
    return [("text", squeeze(text))] if " " in text.strip() else []


def from_json(value):
    if isinstance(value, str):
        return from_string(value)
    if isinstance(value, list):
        return [found for item in value for found in from_json(item)]
    if isinstance(value, dict):
        return [found for item in value.values() for found in from_json(item)]
    return []


TOKEN = re.compile(r"""
    (?P<comment>//[^\n]*|/\*.*?\*/)
  | (?P<string>'(?:[^'\\\n]|\\.)*'|"(?:[^"\\\n]|\\.)*")
  | (?P<template>`)
  | (?P<space>\s+)
  | (?P<word>[\w$]+)
  | (?P<other>.)""", re.S | re.X)
ESCAPE = re.compile(r"\\(?:u\{([0-9a-fA-F]+)\}|u([0-9a-fA-F]{4})|x([0-9a-fA-F]{2})|(.))", re.S)
REGEX = re.compile(r"/(?![*/])(?:[^\\/\[\n]|\\.|\[(?:[^\]\\\n]|\\.)*\])+/[a-z]*")
BEFORE_REGEX = {"return", "typeof", "case", "in", "of", "delete", "void", "throw", "new", "else", "do", "await"}


def unescape(text):
    def one(match):
        code = match[1] or match[2] or match[3]
        if code:
            return chr(int(code, 16))
        return {"n": " ", "t": " ", "r": " ", "\n": ""}.get(match[4], match[4])
    return ESCAPE.sub(one, text)


def template(source, start, out):
    """Read a template literal from its first character. Return its text and its end."""
    text, i = [], start
    while i < len(source) and source[i] != "`":
        if source[i] == "\\":
            text.append(source[i:i + 2])
            i += 2
        elif source.startswith("${", i):
            i = script(source, i + 2, out, inside=True)
            text.append("…")
        else:
            text.append(source[i])
            i += 1
    return unescape("".join(text)), i + 1


def script(source, start, out, inside=False):
    """Add the text strings of a script to out, with strings joined by + as one."""
    i, depth, last, joined, plus = start, 0, "", None, False

    def end():
        nonlocal joined
        if joined is not None:
            out.extend(from_string(joined))
        joined = None

    while i < len(source):
        regex = REGEX.match(source, i) if source[i] == "/" else None
        if regex and (last in BEFORE_REGEX or not re.match(r"[\w$)\]]", last[-1:] or "(")):
            i, last = regex.end(), "/"
            plus = False
            end()
            continue
        match = TOKEN.match(source, i)
        kind, value, i = match.lastgroup, match[0], match.end()
        if kind in ("comment", "space"):
            continue
        if kind in ("string", "template"):
            if kind == "template":
                text, i = template(source, i, out)
            else:
                text = unescape(value[1:-1])
            if plus and joined is not None:
                joined += text
            else:
                end()
                joined = ("…" if plus else "") + text
            plus, last = False, "'"
            continue
        if inside and value == "}" and depth == 0:
            end()
            return i
        depth += {"{": 1, "}": -1}.get(value, 0)
        if value == "+":
            plus = True
        elif joined is not None and plus and kind == "word":
            joined, plus = joined + "…", False
        elif joined is None or not (kind == "word" or value in ".") or last == "'":
            end()
            plus = False
        last = value
    end()
    return i


def from_script(text):
    out = []
    script(text, 0, out)
    return out


def read(path):
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".html":
        return from_html(text)
    return from_json(json.loads(text)) if path.suffix == ".json" else from_script(text)


def sentences(text):
    """Split a block into sentences. Text in backticks is never split."""
    hidden = []

    def hide(match):
        hidden.append(match[0])
        return f"\x00{len(hidden) - 1}\x01"

    text = re.sub(r"`[^`]*`", hide, text)
    parts = re.split(r"(?<=[.!?:])[\"”’')]*\s+(?=[\"“‘'(]?[A-Z\x00\d…])", text)
    return [squeeze(re.sub("\x00(\\d+)\x01", lambda m: hidden[int(m[1])], part)) for part in parts if part.strip()]


def names_things(words, end):
    """Whether the words before the place end name things in the plural, as far as a word list can tell."""
    for i, word in enumerate(words[:end]):
        after = words[i + 1] if i + 1 < len(words) else ""
        if len(word) > 3 and word.endswith("s") and word not in NOT_THINGS and after not in OBJECT and (
                i == 0 or after in FOLLOW or COUNT & set(words[max(0, i - 3):i])):
            return True
        if word.startswith("`") and after == "and" and words[i + 2:i + 3] and words[i + 2].startswith("`"):
            return True
    return False


def names_thing(words):
    return any(word.startswith("`") or word in DETERMINER for word in words)


def pointers(sentence, link=False):
    """The words of a sentence that may point outside it. In a link, "it" and "this" count too."""
    words = WORD.findall(sentence)
    low = [word.lower() for word in words]
    found = []
    for i, word in enumerate(low):
        after = low[i + 1] if i + 1 < len(low) else ""
        if word in ("these", "those", "this", "that") and re.match(r"[a-z`\d]", after) and after not in ALONE:
            continue
        if word in MANY and not names_things(low, i):
            found.append(words[i])
        elif link and word in ONE and not names_thing(low[:i]):
            found.append(words[i])
    return found


def finds(blocks):
    """Return {(sentence, before): words} for the sentences that need a look."""
    result = {}
    for kind, text in blocks:
        if kind == "link":
            words = pointers(text, link=True) or ([text] if VAGUE_LINK.fullmatch(text) else [])
            if words:
                result.setdefault((text, LINK), words)
            continue
        before = ""
        for sentence in sentences(text):
            words = pointers(sentence)
            if words:
                result.setdefault((sentence, before), words)
            before = sentence
    return result


def files(paths, skip=()):
    skip = [Path(name) for name in skip]
    for path in map(Path, paths):
        if not path.exists():
            raise SystemExit(f"error: {path} does not exist")
        names = sorted(p for p in path.rglob("*") if p.is_file() and p.suffix in SUFFIXES) if path.is_dir() else [path]
        yield from (p for p in names if not any(p == s or s in p.parents for s in skip))


def load(path):
    """Return ({(sentence, before): means}, errors) of an accepted file."""
    errors, accepted = [], {}
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {"schema", "accepted"} or data["schema"] != 1 \
            or not isinstance(data["accepted"], list):
        return {}, [f"{path} must be an object with schema 1 and a list named accepted"]
    for entry in data["accepted"]:
        if not isinstance(entry, dict) or set(entry) != ENTRY or not all(isinstance(v, str) for v in entry.values()):
            errors.append(f"an accepted entry needs exactly {', '.join(sorted(ENTRY))}, as text: {entry}")
            continue
        key = (entry["sentence"], entry["before"])
        means = {word.lower() for word in WORD.findall(entry["means"])}
        if not means - MANY - ONE - {"the", "a", "of", ".", "-"}:
            errors.append(f'"{key[0]}" is accepted without saying what the word means there')
        if key in accepted:
            errors.append(f'"{key[0]}" is accepted twice')
        accepted[key] = entry["means"]
    return accepted, errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("paths", nargs="+", help="the built site: folders or HTML, JavaScript and JSON files")
    parser.add_argument("--accepted", help="the course's file of sentences that somebody looked at and kept")
    parser.add_argument("--skip", action="append", default=[], help="a file or folder to leave out, such as the shared shell")
    parser.add_argument("--new", action="store_true", help="print entries for the accepted file, with means left empty")
    args = parser.parse_args(argv)
    accepted, errors = load(args.accepted) if args.accepted else ({}, [])
    listed, read_sentences = {}, 0
    for path in files(args.paths, args.skip):
        blocks = read(path)
        read_sentences += sum(len(sentences(text)) for kind, text in blocks if kind == "text")
        for key, words in finds(blocks).items():
            listed.setdefault(key, (words, []))[1].append(str(path))
    if not read_sentences:
        errors.append("no learner text found. Give the built site")
    fresh = {key: value for key, value in listed.items() if key not in accepted}
    if args.new:
        print(json.dumps([{"sentence": s, "before": b, "means": ""} for s, b in fresh], indent=2, ensure_ascii=False))
        return 0
    for (sentence, before), (words, where) in fresh.items():
        more = f" and {len(where) - 1} more" if len(where) > 1 else ""
        print(f'{where[0]}{more}\n  {", ".join(words)}: "{sentence}"')
        if before:
            print(f"  before it: {before}")
    for sentence, before in accepted:
        if (sentence, before) not in listed:
            errors.append(f'"{sentence}" is accepted, but no longer stands in the course after "{before}". Remove the entry')
    for error in errors:
        print("error:", error, file=sys.stderr)
    print(f"{read_sentences} sentences read, {len(listed)} listed, {len(listed) - len(fresh)} accepted, "
          f"{len(fresh)} to reword or accept")
    return 1 if fresh or errors else 0


if __name__ == "__main__":
    sys.exit(main())
