"""Python loads this at startup. It works around a crash in the standard library.

Sumatra lists a script's packages with modulefinder, which fails on namespace packages
(their spec has no loader). Sumatra hides the error, and the record then silently lacks
numpy, numba and Pillow. Reporting "not importable" instead lets the scan carry on.
"""

import modulefinder

_original = modulefinder._find_module


def _find_module(name, path=None):
    try:
        return _original(name, path)
    except AttributeError:
        raise ImportError(name) from None


modulefinder._find_module = _find_module
