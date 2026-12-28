# SPDX-License-Identifier: MIT
# A course's own Sphinx configuration for the fixture project, as a course writes one when the
# project's conf.py cannot run as it is. It takes the project's settings from that file.
import os

exec(open(os.environ["MANUALS_UPSTREAM_CONF"]).read())
project = "Fixture Docs (course conf)"
