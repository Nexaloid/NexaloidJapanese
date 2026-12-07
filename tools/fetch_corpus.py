#!/usr/bin/env python3
"""Fetch the Japanese corpora through the generic data-factory registry.

The registry lives in `NexaloidData/tools/fetch_language_corpus.py`; this wrapper only
points it at this repository's data directory.
"""

from __future__ import annotations

import sys

import _paths  # noqa: F401 - sets NEXALOID_LANG_DATA_ROOT and sys.path
from fetch_language_corpus import main

if __name__ == "__main__":
    sys.exit(main(["--tag", "ja", *sys.argv[1:]]))
