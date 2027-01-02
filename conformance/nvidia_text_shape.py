"""Sort a run of words by its shape, for the NVIDIA text rule (LC-28, LC-29).

    python3 nvidia_text_shape.py --version
    python3 nvidia_text_shape.py < spans.json > classes.json

The second form reads a JSON list of spans and writes a JSON list of the same
length, with "list", "unbroken" or "other" for each span. It never prints a
span's words.

A span is one whole run, not a window of a longer one, as it stands in the
copy: from the first character of its first word to the last character of
its last word, with everything in between. It is cut from the same text the
words were counted in. `span_of` cuts it from that text.

The owner approved this sorting on 2027-01-02 as a deliberate exception to
LC-28 (docs/licensing-checklist.md, "NVIDIA text"). It applies only in a copy
from a project outside snowch-labs, never in a course's or runtime's own
files, nor in text that a snowch-labs build or patch adds to a copy. The tool
does not know which text that is; the licence review does.

- "list": a number or letter list. Every word is a number or has one or two
  characters, or the run uses no more than two different words.
- "unbroken": an unbroken string. The span holds no space, tab, line break
  or slash, and no hyphen joins two words of three or more letters.
- "other": anything else, and a span with no words. Such a run is found or
  decided one by one, as LC-28 says.

How it reads a span, so that the answer never depends on judgement:

- A word is a run of ASCII letters and digits, with case ignored. This is how
  the runtime measurements count words. Any other character separates words.
- A number is a word of digits only.
- A space, tab or line break is any character that Python calls whitespace,
  any control or invisible format character, such as a zero-width space or a
  soft hyphen, and the blank-looking fillers and joiners in BLANKS (COMBINING
  GRAPHEME JOINER, the Hangul fillers, the Khmer inherent vowels and BRAILLE
  PATTERN BLANK).
- A slash is "/" or one of the look-alikes in SLASHES: FRACTION SLASH,
  DIVISION SLASH, FULLWIDTH SOLIDUS, BIG SOLIDUS, the box-drawing and
  mathematical rising diagonals, and COMBINING LONG SOLIDUS OVERLAY.
- For the hyphen test, the span is cut into pieces of letters and digits, in
  any script, and the gaps between them. A gap that holds any dash (Unicode
  category Pd, or one of DASHES: MINUS SIGN, HYPHEN BULLET, MODIFIER LETTER
  MINUS SIGN and HEAVY MINUS SIGN) joins the pieces on its two sides. The
  span is not unbroken when two joined pieces are both letters only, each of
  three or more letters.
- Only the characters named here are treated as look-alikes. The answer also
  depends on Python's Unicode database, so the licence review records the
  Python version and unicodedata.unidata_version with VERSION.

The list test runs first. A span that passes it is a list even when it is
also unbroken.

Any change to what this module returns for some span is a change to LC-28.
It needs a new VERSION, an entry in docs/licensing/review-history.md and the
owner's approval. The licence review names VERSION and the shared commit it
used. Standard library only.
"""
import argparse
import json
import re
import sys
import unicodedata

VERSION = "1.0.0"
LIST, UNBROKEN, OTHER = "list", "unbroken", "other"
CLASSES = (LIST, UNBROKEN, OTHER)

WORD = re.compile(r"[A-Za-z0-9]+")
SLASHES = frozenset("/\u2044\u2215\uff0f\u29f8\u2571\u27cb\u0338")
BLANKS = frozenset("\u034f\u115f\u1160\u17b4\u17b5\u2800\u3164\uffa0")
DASHES = frozenset("\u2212\u2043\u02d7\u2796")
BREAK_CATEGORIES = frozenset(("Cc", "Cf", "Zs", "Zl", "Zp"))


def words(text):
    """The words of text, in lower case."""
    return [m.group(0).lower() for m in WORD.finditer(text)]


def span_of(text, first, count):
    """The span of the run of count words that starts at word number
    first (from 0) of text. None when text has fewer words."""
    found = list(WORD.finditer(text))
    if first < 0 or count < 1 or first + count > len(found):
        return None
    return text[found[first].start():found[first + count - 1].end()]


def is_list(span):
    """Every word is a number or has one or two characters, or there are
    at most two different words. A span with no words is not a list."""
    ws = words(span)
    if not ws:
        return False
    return all(w.isdigit() or len(w) <= 2 for w in ws) or len(set(ws)) <= 2


def _is_break(ch):
    return (ch.isspace() or ch in BLANKS
            or unicodedata.category(ch) in BREAK_CATEGORIES)


def _is_dash(ch):
    return ch in DASHES or unicodedata.category(ch) == "Pd"


def _pieces(span):
    """Cut span into alternating pieces of letters and digits, and gaps,
    as [(is_piece, text)]."""
    out = []
    for ch in span:
        kind = ch.isalnum()
        if out and out[-1][0] == kind:
            out[-1] = (kind, out[-1][1] + ch)
        else:
            out.append((kind, ch))
    return out


def _hyphen_joins_words(span):
    parts = _pieces(span)
    for i in range(1, len(parts) - 1):
        is_piece, gap = parts[i]
        if is_piece or not any(_is_dash(ch) for ch in gap):
            continue
        left, right = parts[i - 1][1], parts[i + 1][1]
        if (left.isalpha() and right.isalpha()
                and len(left) >= 3 and len(right) >= 3):
            return True
    return False


def is_unbroken(span):
    """No space, tab, line break or slash, and no hyphen joining two words
    of three or more letters. A span with no words is not unbroken."""
    if not words(span):
        return False
    if any(_is_break(ch) or ch in SLASHES for ch in span):
        return False
    return not _hyphen_joins_words(span)


def classify(span):
    """"list", "unbroken" or "other" for a run's span (a str)."""
    if not isinstance(span, str):
        raise TypeError("a span is a str; decode bytes first")
    if is_list(span):
        return LIST
    if is_unbroken(span):
        return UNBROKEN
    return OTHER


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--version", action="store_true",
                        help="print the version and exit")
    args = parser.parse_args(argv)
    if args.version:
        print(VERSION)
        return 0
    spans = json.load(sys.stdin)
    if not isinstance(spans, list) or not all(
            isinstance(s, str) for s in spans):
        print("error: expected a JSON list of strings on stdin",
              file=sys.stderr)
        return 2
    json.dump([classify(s) for s in spans], sys.stdout)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
