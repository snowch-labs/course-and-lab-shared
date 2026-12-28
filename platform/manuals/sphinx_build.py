"""Build listed pages of a Sphinx project, for render.py. Runs with the Python of the project's
pinned Sphinx environment. Reads JSON on stdin:
  {"srcdir", "outdir", "doctreedir", "docs": [paths of the listed pages], "overrides": {...},
   "python_path": [dirs]}
Writes JSON on stdout: {"version", "warnings", "docs": {path: {"html", "deps"}}, "images": {...}}.
"deps" are the files the page was made from, as absolute paths: its own source, files it
includes, and the module files autodoc read docstrings from. "images" maps each image's name in
_images/ to its source file. The theme is Sphinx's plain "basic", so the page body can be
found the same way for every project.
"""
import io
import json
import os
import sys

args = json.load(sys.stdin)
for p in args.get("python_path", []):
    sys.path.insert(0, p)
import sphinx  # noqa: E402
from sphinx.application import Sphinx  # noqa: E402

status, warning = io.StringIO(), io.StringIO()
overrides = dict(args.get("overrides", {}), html_theme="basic")
app = Sphinx(args["srcdir"], args["srcdir"], args["outdir"], args["doctreedir"], "html",
             confoverrides=overrides, status=status, warning=warning, freshenv=True)
app.build(False, [os.path.abspath(d) for d in args["docs"]])
env = app.env
out = {"version": sphinx.__version__, "warnings": [w for w in warning.getvalue().splitlines() if w.strip()],
       "docs": {}, "images": {}}
for path in args["docs"]:
    docname = env.path2doc(os.path.abspath(path))
    if docname is None:
        print(f"{path} is not a document of this Sphinx project", file=sys.stderr)
        sys.exit(1)
    deps = {os.path.abspath(path)}
    for d in env.dependencies.get(docname, ()):
        deps.add(os.path.normpath(os.path.join(args["srcdir"], str(d))))
    html = open(os.path.join(args["outdir"], docname + ".html"), encoding="utf-8").read()
    out["docs"][path] = {"docname": docname, "html": html, "deps": sorted(deps)}
for src, (docnames, unique) in env.images.items():
    out["images"][unique] = os.path.normpath(os.path.join(args["srcdir"], src))
print(json.dumps(out))
