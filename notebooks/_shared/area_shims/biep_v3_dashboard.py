"""Canonical compatibility shim for `notebooks._shared.area_shims.biep_v3_dashboard`.

Fixes the `biiep_v3_dashboard.py` filename typo so all 8 BIEP v3 jurisdiction
dashboards (`00_biep_v3_dashboard_template.py`, `19..27_*_dashboard.py`) import cleanly.
"""

from __future__ import annotations

from notebooks._shared.area_shims.biiep_v3_dashboard import *  # noqa: F401, F403
