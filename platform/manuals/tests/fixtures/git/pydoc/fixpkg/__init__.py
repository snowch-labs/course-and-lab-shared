"""A package for the manual set tests: autodoc reads its docstrings."""


def greet(name, times=1):
    """Return a greeting for *name*, repeated *times* times.

    :param name: who to greet
    :param times: how many times
    """
    return " ".join(["Hello, " + name] * times)


def shout(text):
    """Return *text* in capitals. See :ref:`other-things`."""
    return text.upper()
