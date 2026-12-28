"""A module whose docstring names the machine it is imported on, as NumPy's scalar aliases do."""
import platform


def alias():
    pass


alias.__doc__ = """A function for the platform tests.

Alias on this platform (%s %s).""" % (platform.system(), platform.machine())
