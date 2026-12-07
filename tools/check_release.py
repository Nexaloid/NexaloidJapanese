#!/usr/bin/env python3
"""Release gate for the Japanese language pack.

L1 is the shippable floor for a dictionary-only pack: it must beat the cluster baseline
on the frozen dev split and satisfy the merge limit. L2 is the external baseline the
pack has to reach on the untouched test split — SudachiPy `core` in C mode, measured
on the same gold (0.946).

    python tools/check_release.py --l1
    python tools/check_release.py --l1 --l2
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys

import _paths


def gate(gold: str, threshold: float, release: bool, max_merge_ratio: float) -> int:
    command = [
        sys.executable,
        str(_paths.CORE / "tools" / "check_language_pack_quality.py"),
        "--tag",
        _paths.TAG,
        "--pack",
        str(_paths.PACK_DIR),
        "--gold",
        str(_paths.GOLD_DIR / f"{gold}.jsonl"),
        "--sources",
        str(_paths.TAG_ROOT / "sources.json"),
        "--threshold",
        str(threshold),
        "--max-merge-ratio",
        str(max_merge_ratio),
    ]
    if release:
        command.append("--release")
    result = subprocess.run(command, cwd=str(_paths.CORE))
    return result.returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--l1", action="store_true", help="dev split must clear the L1 floor")
    parser.add_argument("--l2", action="store_true", help="test split must clear the L2 floor")
    args = parser.parse_args(argv)

    config = json.loads((_paths.ROOT / "domain.json").read_text(encoding="utf-8"))
    language = config["language"]
    if not _paths.PACK_DIR.is_dir():
        raise SystemExit(f"pack not found at {_paths.PACK_DIR}; run tools/build_pack.py")

    checks = args.l1 or args.l2
    if not checks:
        args.l1 = True

    failed = 0
    merge_limit = float(language.get("max_merge_ratio", 0.03))
    if args.l1:
        print(f"L1 gate\ttag={_paths.TAG}\tthreshold={language['min_l1_f1']}\tgold=dev")
        failed += gate("dev", float(language["min_l1_f1"]), release=False, max_merge_ratio=merge_limit) != 0
    if args.l2:
        print(f"L2 gate\ttag={_paths.TAG}\tthreshold={language['min_l2_f1']}\tgold=test")
        failed += gate("test", float(language["min_l2_f1"]), release=True, max_merge_ratio=merge_limit) != 0

    print("release gate\t" + ("PASS" if failed == 0 else "FAIL"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
