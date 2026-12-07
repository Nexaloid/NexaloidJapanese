#!/usr/bin/env python3
"""Mine Japanese Wikipedia for curated terms: titles, section headings, bold text.

An editor writing `[[東京大学]]`, `== 歴史 ==` or `'''明治維新'''` has decided that
those characters form a unit. That is the cheapest word list available without a
segmenter, and it is the same signal that lifted the Thai pack.

Streaming on purpose: the dump is 4.8 GB compressed, each page is parsed as soon as
its `</page>` arrives, and only counts are kept.

    python tools/mine_wikipedia_terms.py --dump <jawiki.xml.bz2> --out <terms.tsv>
"""

from __future__ import annotations

import argparse
import bz2
import re
import sys
from collections import Counter
from pathlib import Path

import _paths

WORD = re.compile(r"^[\u3040-\u30ff\u4e00-\u9fff\u30fc\u3005\u3006]+$")
TITLE = re.compile(r"<title>([^<]*)</title>")
TEXT_OPEN = re.compile(r"<text[^>]*>")
TEXT_CLOSE = re.compile(r"</text>")
LINK_TARGET = re.compile(r"\[\[([^\]|#]+)")
HEADING = re.compile(r"^=+\s*(.+?)\s*=+$", re.MULTILINE)
BOLD = re.compile(r"'''([^'\n]{2,60})'''")
REDIRECT = re.compile(r"^#\s*(?:REDIRECT|転送)", re.IGNORECASE)

# Namespaces whose titles are bookkeeping, not vocabulary.
SKIP_PREFIXES = (
    "カテゴリ:", "Category:", "ファイル:", "File:", "画像:", "Image:",
    "Wikipedia:", "Template:", "テンプレート:", "Help:", "ヘルプ:",
    "Portal:", "プロジェクト:", "プロジェクト・ノート:", "利用者:", "User:",
    "MediaWiki:", "特別:", "Special:", "ノート:", "Talk:",
)


def page_text(block: str) -> tuple[str, str] | None:
    title_match = TITLE.search(block)
    if title_match is None:
        return None
    title = title_match.group(1).strip()
    open_match = TEXT_OPEN.search(block)
    close_match = TEXT_CLOSE.search(block)
    if open_match is None or close_match is None or close_match.start() <= open_match.end():
        return None
    return title, block[open_match.end():close_match.start()]


def collect(terms: Counter, title: str, text: str) -> None:
    if not title.startswith(SKIP_PREFIXES) and WORD.match(title):
        terms[title] += 1
    if REDIRECT.match(text.lstrip()[:20]):
        return
    for match in LINK_TARGET.finditer(text):
        term = match.group(1).strip().replace(" ", "").replace("\u3000", "")
        if ":" in term or not WORD.match(term) or len(term) < 2 or len(term) > 20:
            continue
        terms[term] += 1
    for pattern in (HEADING, BOLD):
        for match in pattern.finditer(text):
            term = match.group(1).strip().replace(" ", "").replace("\u3000", "")
            if not WORD.match(term) or len(term) < 2 or len(term) > 20:
                continue
            terms[term] += 1


def mine(dump: Path, limit_pages: int = 0) -> tuple[Counter, int]:
    terms: Counter = Counter()
    pages = 0
    pending = ""
    with bz2.open(dump, "rt", encoding="utf-8", errors="replace") as handle:
        while True:
            chunk = handle.read(1 << 22)
            if not chunk:
                break
            buffer = pending + chunk
            pieces = buffer.split("</page>")
            pending = pieces.pop()
            for piece in pieces:
                parsed = page_text(piece)
                if parsed is None:
                    continue
                collect(terms, *parsed)
                pages += 1
                if limit_pages and pages >= limit_pages:
                    return terms, pages
    return terms, pages


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dump", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--limit-pages", type=int, default=0, help="stop after N pages")
    parser.add_argument("--min-freq", type=int, default=2)
    args = parser.parse_args(argv)

    dump = args.dump or (_paths.TAG_ROOT / "raw" / "wikipedia" / "jawiki-pages-articles.xml.bz2")
    if not dump.is_file():
        raise SystemExit(f"missing dump: {dump}; run tools/fetch_corpus.py")
    out = args.out or (_paths.TAG_ROOT / "clean" / "wikipedia-ja.terms.tsv")

    terms, pages = mine(dump, args.limit_pages)
    kept = {term: count for term, count in terms.items() if count >= args.min_freq}
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="\n") as handle:
        for term, count in sorted(kept.items(), key=lambda item: (-item[1], item[0])):
            handle.write(f"{term}\t{count}\n")
    print(f"pages\t{pages}\tterms\t{len(terms)}\tkept\t{len(kept)}\tout\t{out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())