"""Build listed pages of a Sphinx project, for render.py. Runs with the Python of the build's
pinned virtual environment (python -I). Reads JSON on stdin:
  {"srcdir", "outdir", "doctreedir", "docs": [document names], "overrides": {...},
   "python_path": [dirs], "must_not_install": [distributions], "titles_from": dir}
Writes JSON on stdout:
  {"version", "python", "machine", "site_packages", "images": {name in _images/: source file},
   "docs": {docname: {"html", "deps", "docstring_files", "title_files", "titled_refs", "warnings"}}}
"deps" are the files Sphinx records a page as made from (its source, includes, autodoc
modules); "docstring_files" the Python files autodoc took docstrings from, where Python can
tell. A reference (:ref: or :doc:) to a section or page outside the build gets the title
that Sphinx gives it in the whole project, read from the target's source under titles_from
("title_files"), so the page's text is the same as upstream; it is shown without a link.
"""
import collections
import glob
import importlib.metadata
import importlib.util
import inspect
import io
import json
import os
import platform
import re
import site
import sys

args = json.load(sys.stdin)
for p in args.get("python_path", []):
    sys.path.insert(0, p)
# Numba, however it is there (a package, a dependency, or a directory on python_path), never
# comes with numba-cuda, whose docstrings replace numba.cuda's.
forbidden = list(args.get("must_not_install", []))
if importlib.util.find_spec("numba") is not None and "numba-cuda" not in forbidden:
    forbidden.append("numba-cuda")
for name in forbidden:
    try:
        importlib.metadata.distribution(name)
    except importlib.metadata.PackageNotFoundError:
        continue
    print(f"{name} is installed in the build environment, and the build forbids it (must_not_install)", file=sys.stderr)
    sys.exit(1)
sys.path.insert(0, args["srcdir"])

import sphinx  # noqa: E402
from docutils import nodes  # noqa: E402
from sphinx.application import Sphinx  # noqa: E402

UNDERLINE = re.compile(r"^([!-/:-@\[-`{-~])\1{2,}\s*$")


def rst_titles(root):
    """{label: (title, file)} and {docname: (title, file)} for every .rst under root: a label is
    the line ".. _name:" before a section title, as Sphinx's std domain records it."""
    labels, docs = {}, {}
    for f in sorted(glob.glob(os.path.join(root, "**", "*.rst"), recursive=True)):
        try:
            lines = open(f, encoding="utf-8").read().splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        pending = []
        doc = os.path.splitext(os.path.relpath(f, root))[0].replace(os.sep, "/")
        i = 0
        while i < len(lines):
            line = lines[i]
            m = re.match(r"^\.\. _([^:`]+|`[^`]+`):\s*$", line)
            if m:
                pending.append(m.group(1).strip("`").lower())
                i += 1
                continue
            if not line.strip():
                i += 1
                continue
            title = None
            if UNDERLINE.match(line) and i + 2 < len(lines) and UNDERLINE.match(lines[i + 2]) and lines[i + 1].strip():
                title, i = lines[i + 1].strip(), i + 3
            elif i + 1 < len(lines) and line.strip() and not line.startswith(" ") and UNDERLINE.match(lines[i + 1]) \
                    and len(lines[i + 1].rstrip()) >= len(line.rstrip()):
                title, i = line.strip(), i + 2
            else:
                i += 1
            if title is not None:
                text = plain_title(title)
                for lab in pending:
                    labels.setdefault(lab, (text, f))
                docs.setdefault(doc, (text, f))
            pending = []
    return labels, docs


def plain_title(t):
    """A title's text as Sphinx shows it in a reference: inline markup removed."""
    t = re.sub(r":[\w:+-]+:`([^`<]*?)\s*(?:<[^>]*>)?`", r"\1", t)
    t = re.sub(r"``(.*?)``", r"\1", t)
    t = re.sub(r"`([^`<]*?)\s*(?:<[^>]*>)?`_{0,2}", r"\1", t)
    t = re.sub(r"\*\*(.*?)\*\*|\*(.*?)\*", lambda m: m.group(1) or m.group(2), t)
    return t.replace("\\", "")


LABELS, DOCTITLES = rst_titles(args["titles_from"])
STATE = collections.defaultdict(lambda: {"docstring_files": {}, "title_files": set(), "titled_refs": 0,
                                             "explicit_refs": 0, "objects": {}})


def missing_reference(app, env, node, contnode):
    if node.get("refdomain") != "std" or node.get("reftype") not in ("ref", "doc"):
        return None
    if node.get("refexplicit"):
        # the reference gives its own text, which Sphinx shows whether the target is found or not
        STATE[node.get("refdoc") or env.docname]["explicit_refs"] += 1
        return contnode.deepcopy()
    target = node["reftarget"]
    if node["reftype"] == "ref":
        hit = LABELS.get(target.lower())
    else:
        doc = target.lstrip("/") if target.startswith("/") else \
            os.path.normpath(os.path.join(os.path.dirname(node.get("refdoc", "")), target)).replace(os.sep, "/")
        hit = DOCTITLES.get(doc)
    if not hit:
        return None
    st = STATE[node.get("refdoc") or env.docname]
    st["title_files"].add(hit[1])
    st["titled_refs"] += 1
    new = contnode.deepcopy()
    new.children = []
    new += nodes.Text(hit[0])
    return new


def docstring_source(app, what, name, obj, options, lines):
    target = obj.fget if isinstance(obj, property) else obj
    try:
        target = inspect.unwrap(target) if callable(target) else target
        f = inspect.getsourcefile(target if (inspect.isclass(target) or inspect.isroutine(target)
                                             or inspect.ismodule(target)) else type(target))
    except (TypeError, ValueError):
        f = None
    if f and inspect.isclass(target):
        # For a class, Python names the file of the module the class says it is from, even for a
        # compiled class: count the file only if it defines the class.
        try:
            src = open(f, encoding="utf-8").read()
        except OSError:
            src = ""
        if not re.search(rf"^\s*class\s+{re.escape(target.__name__)}\b", src, re.M):
            f = None
    if f:
        STATE[app.env.docname]["docstring_files"].setdefault(os.path.abspath(f), f"{what} {name}")
    # Every object a page documents, with its docstring as autodoc reads it (inherited too), so
    # that render.py can find the file the text is in: it may be set from another file
    # (NumPy's add_newdoc) or belong to a compiled object, where Python cannot name a file.
    try:
        doc = inspect.getdoc(obj) or ""
    except Exception:
        doc = ""
    if app.env.docname and doc.strip():
        STATE[app.env.docname]["objects"].setdefault(name, {"what": what, "file": os.path.abspath(f) if f else None,
                                                           "doc": doc})


status, warning = io.StringIO(), io.StringIO()
# No inventories: a reference that intersphinx would resolve from another project's objects.inv
# (fetched at build time, not pinned) stays unresolved, and gets its title from the pinned
# source or stops the build. build.sh also gives this step no network.
overrides = dict(args.get("overrides", {}), html_theme="basic", intersphinx_mapping={},
                 intersphinx_disabled_reftypes=["*"])
app = Sphinx(args["srcdir"], args["srcdir"], args["outdir"], args["doctreedir"], "html",
             confoverrides=overrides, status=status, warning=warning, freshenv=True)
app.connect("missing-reference", missing_reference, priority=900)
if "sphinx.ext.autodoc" in app.extensions:
    app.connect("autodoc-process-docstring", docstring_source)
app.build(True)
env = app.env
inventories = getattr(env, "intersphinx_named_inventory", None) or getattr(env, "intersphinx_inventory", None)
if inventories:
    print("an intersphinx inventory was loaded: the build may not use one (its text and links are not pinned)",
          file=sys.stderr)
    sys.exit(1)
warnings = [w for w in warning.getvalue().splitlines() if w.strip()]
out = {"version": sphinx.__version__, "python": platform.python_version(),
       "machine": f"{platform.system()} {platform.machine()}",
       "site_packages": site.getsitepackages(), "docs": {}, "images": {}}
for docname in args["docs"]:
    if docname not in env.all_docs:
        print(f"{docname} was not built: is it a document of the project, or an object autosummary knows?\n"
              + "\n".join(warnings[-20:]), file=sys.stderr)
        sys.exit(1)
    src = env.doc2path(docname)
    deps = {os.path.abspath(str(src))}
    for d in env.dependencies.get(docname, ()):
        deps.add(os.path.normpath(os.path.join(args["srcdir"], str(d))))
    st = STATE[docname]
    page = open(os.path.join(args["outdir"], docname + ".html"), encoding="utf-8").read()
    srcname = os.path.relpath(str(src), args["srcdir"])
    out["docs"][docname] = {"html": page, "deps": sorted(deps), "docstring_files": sorted(st["docstring_files"]),
                            "docstring_objects": st["docstring_files"], "objects": st["objects"],
                            "title_files": sorted(st["title_files"]), "titled_refs": st["titled_refs"],
                            "explicit_refs": st["explicit_refs"],
                            "warnings": [w for w in warnings if srcname in w
                                         or f"docstring of {docname.rsplit('/', 1)[-1]}" in w]}
# Extensions loaded from files of the project (not installed packages): they can add text to
# a page, so render.py commits them with every page of the build.
roots = [os.path.realpath(r) for r in (args["srcdir"], os.environ.get("MANUALS_REPOSITORY", "")) if r]
out["extension_files"] = sorted({os.path.realpath(f) for f in (getattr(getattr(ext, "module", None), "__file__", None)
                                                              for ext in app.extensions.values())
                                 if f and any(os.path.realpath(f).startswith(r + os.sep) for r in roots)})
for src, (docnames, unique) in env.images.items():
    out["images"][unique] = os.path.normpath(os.path.join(args["srcdir"], src))
print(json.dumps(out))
