"""Pytest configuration for `sruth/cianchosaint/tests`.

Prevents `sruth/cianchosaint/tests/dlt/` from shadowing the third-party `dlt`
package when pytest prepends `sruth/cianchosaint/tests` to `sys.path`.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

_TESTS_DIR = Path(__file__).resolve().parent
_saved_path = list(sys.path)
try:
    sys.path = [p for p in sys.path if Path(p or ".").resolve() != _TESTS_DIR]
    if "dlt" in sys.modules and not hasattr(sys.modules["dlt"], "resource"):
        del sys.modules["dlt"]
    importlib.import_module("dlt")
finally:
    sys.path = _saved_path
