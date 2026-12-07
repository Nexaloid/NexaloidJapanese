#!/usr/bin/env python3
"""Cheap repository invariants that need neither the corpus nor the native library.

Used by CI: JSON parses, gold has the frozen split sizes, the tracked lexicon exists,
raw downloads are not tracked, and a present pack manifest matches its files.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAG = "ja"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    failures = []

    for path in (ROOT / "domain.json", ROOT / "data" / "languages" / TAG / "sources.json"):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{path}: {exc}")

    gold = ROOT / "data" / "languages" / TAG / "gold"
    for name, expected in (("dev", 507), ("test", 543)):
        path = gold / f"{name}.jsonl"
        if not path.is_file():
            failures.append(f"missing gold {path}")
            continue
        rows = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if len(rows) != expected:
            failures.append(f"{path}: {len(rows)} sentences, expected {expected}")

    lexicon = ROOT / "data" / "languages" / TAG / "derived" / f"{TAG}_lexicon.tsv"
    if not lexicon.is_file():
        failures.append(f"missing lexicon {lexicon}")
    elif sum(1 for _ in lexicon.open(encoding="utf-8")) < 100_000:
        failures.append(f"{lexicon}: fewer than 100k entries")

    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for pattern in (f"data/languages/{TAG}/raw/", f"data/languages/{TAG}/clean/"):
        if pattern not in ignore:
            failures.append(f".gitignore does not exclude {pattern}")

    manifest = ROOT / "releases" / f"pack-{TAG}" / "manifest.json"
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        for key in ("pack", "lexicon", "gold"):
            if key not in data:
                failures.append(f"{manifest}: missing {key}")
        pinned = data.get("gold", {}).get("test", {}).get("sha256")
        if pinned and (gold / "test.jsonl").is_file() and sha256(gold / "test.jsonl") != pinned:
            failures.append("gold/test.jsonl changed after the manifest was written")

    for failure in failures:
        print(f"FAIL {failure}")
    print(f"repo invariants {'PASS' if not failures else 'FAIL'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
