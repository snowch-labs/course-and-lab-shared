# Sphinx configuration of the manual set tests' fixture project.
import os
import sys

sys.path.insert(0, os.path.abspath("../.."))
project = "Fixture Docs"
copyright = "2026, Christopher Snow"
extensions = ["sphinx.ext.autodoc", "sphinx.ext.autosummary"]
templates_path = ["_templates"]
html_theme = "alabaster"
