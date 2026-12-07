"""Resolve the repositories this one depends on and point the generic tools here.

Every tool imports this module first. It sets `NEXALOID_LANG_DATA_ROOT` so the
generic NexaloidData tools read `NexaloidJapanese/data/languages` instead of their own
checkout, and it puts the generic tool directory and the Python binding on `sys.path`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = Path(os.environ.get("NEXALOID_CORE_DIR") or (ROOT.parent / "Nexaloid")).resolve()
FACTORY = Path(os.environ.get("NEXALOID_DATA_DIR") or (ROOT.parent / "NexaloidData")).resolve()

if not CORE.is_dir():
    raise SystemExit(f"Nexaloid core not found at {CORE}; set NEXALOID_CORE_DIR")
if not (FACTORY / "tools").is_dir():
    raise SystemExit(f"NexaloidData not found at {FACTORY}; set NEXALOID_DATA_DIR")

os.environ.setdefault("NEXALOID_LANG_DATA_ROOT", str(ROOT / "data" / "languages"))

for path in (FACTORY / "tools", CORE / "bindings" / "python" / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

TAG = "ja"
TAG_ROOT = Path(os.environ["NEXALOID_LANG_DATA_ROOT"]) / TAG
GOLD_DIR = TAG_ROOT / "gold"
DERIVED = TAG_ROOT / "derived"
PACK_DIR = ROOT / "releases" / "pack-ja"
