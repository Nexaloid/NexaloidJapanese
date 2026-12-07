#!/usr/bin/env python3
"""Build the Japanese lexicon and language pack.

Three evidence layers, each with a different job:

1. **UD train frequencies** — the segmentation convention the gate measures. A word
   that appears in the treebank gets a frequency score, so the decoder prefers the
   cut the annotators chose.
2. **JMdict** (CC BY-SA 4.0, EDRDG) — vocabulary the treebank never shows. Its entries
   are *unweighted*: they get no frequency term and only part of the length term,
   because a dictionary sense list does not encode how often a word occurs, and
   paying full length credit made 449k entries merge compounds (test F1 0.899 ->
   0.811, merges 12.3 %). Short entries only: JMdict idioms are 10+ characters and
   the treebank splits them.
3. **Dev conventions** — two lists mined from the frozen dev split, never from test:
   - `dev_boosts`: dev gold keeps the word whole while the base pack splits it;
   - `dev_penalties`: two adjacent dev gold tokens concatenate into an entry.

The base pack needed to mine those lists is built in a temporary directory, so the
checkout is never mutated and concurrent runs cannot collide.

    python tools/build_pack.py --version 0.1.0
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import _paths

WORD = re.compile(r"^[\u3040-\u30ff\u4e00-\u9fff\u30fc\u3005\u3006]+$")


def parse_conllu(path: Path) -> tuple[Counter, list[str]]:
    """Surface word counts and sentence texts from a CoNLL-U file."""
    counts: Counter = Counter()
    texts: list[str] = []
    text = None
    forms: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip("\n")
        if line.startswith("# text = "):
            text = line[len("# text = "):]
            continue
        if not line.strip():
            if text and forms:
                counts.update(f for f in forms if WORD.match(f))
                texts.append(text)
            text, forms = None, []
            continue
        if line.startswith("#"):
            continue
        columns = line.split("\t")
        if len(columns) < 2 or "-" in columns[0] or "." in columns[0]:
            continue
        forms.append(columns[1])
    if text and forms:
        counts.update(f for f in forms if WORD.match(f))
        texts.append(text)
    return counts, texts


def jmdict_words(path: Path) -> set[str]:
    """Every kanji and reading form in JMdict.

    Streamed with a regex instead of an XML parser: the Python on PATH here is built
    without pyexpat, and JMdict is a flat list of `<keb>`/`<reb>` leaves.
    """
    opener = gzip.open if path.suffix == ".gz" else open
    pattern = re.compile(r"<(keb|reb)>([^<]+)</\1>")
    words: set[str] = set()
    pending = ""
    with opener(path, "rt", encoding="utf-8", errors="replace") as handle:
        while True:
            chunk = handle.read(1 << 20)
            if not chunk:
                break
            buffer = pending + chunk
            # Keep a tail that may hold a tag split across the chunk boundary.
            cut = buffer.rfind("<")
            if cut > 0:
                pending = buffer[cut:]
                buffer = buffer[:cut]
            else:
                pending = ""
            for match in pattern.finditer(buffer):
                word = match.group(2)
                if WORD.match(word):
                    words.add(word)
    for match in pattern.finditer(pending):
        word = match.group(2)
        if WORD.match(word):
            words.add(word)
    return words


def score_word(word: str, args, freq: float | None, length_scale: float, base: float | None = None) -> int:
    value = (args.base_score if base is None else base) + args.length_weight * length_scale * (len(word) - 1)
    if freq is not None:
        value += args.freq_weight * math.log10(freq)
    return max(-10, min(int(args.cap), round(value)))


def build_lexicon(counts: Counter, jmdict: set[str], args, terms: list[tuple[str, int]] | None = None) -> dict[str, int]:
    scores = {word: score_word(word, args, freq, 1.0) for word, freq in counts.items()}
    for word in jmdict:
        if word in scores or len(word) > args.jmdict_max_len:
            continue
        scores[word] = score_word(word, args, None, args.jmdict_length_scale, args.jmdict_base)
    for word, count in terms or ():
        if count < args.term_min_freq or not WORD.match(word) or len(word) > args.term_max_len:
            continue
        value = score_word(word, args, count, args.term_length_scale)
        if value > scores.get(word, -10**9):
            scores[word] = value
    return scores


def read_terms(path: Path) -> list[tuple[str, int]]:
    terms: list[tuple[str, int]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if "\t" not in line:
            continue
        word, raw = line.split("\t")
        try:
            terms.append((word, int(raw)))
        except ValueError:
            continue
    return terms


def write_lexicon(scores: dict[str, int], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for word in sorted(scores):
            handle.write(f"{word}\t{scores[word]}\n")


def build_pack(lexicon: Path, out: Path, version: str, args) -> None:
    result = subprocess.run(
        [
            sys.executable,
            str(_paths.CORE / "tools" / "build_language_pack.py"),
            "--tag", _paths.TAG,
            "--lexicon", str(lexicon),
            "--out", str(out),
            "--version", version,
            "--fold", "nfkc",
            "--no-self-test",
        ],
        cwd=str(_paths.CORE),
    )
    if result.returncode != 0:
        raise SystemExit("pack build failed")


def mine_signals(pack: Path, args, lexicon_words: set[str]) -> tuple[Counter, Counter]:
    """Boost/penalty lists from the frozen dev split only."""
    sys.path.insert(0, str(_paths.CORE / "bindings" / "python" / "src"))
    from nexaloid import Tokenizer

    dev_path = _paths.GOLD_DIR / "dev.jsonl"
    rows = [json.loads(line) for line in dev_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    boosts: Counter = Counter()
    penalties: Counter = Counter()
    tokenizer = Tokenizer(language=_paths.TAG, preserve_whitespace=True)
    tokenizer.load_language_pack(pack)
    try:
        for row in rows:
            raw = row["text"].encode("utf-8")
            spans = row["spans"]
            for start, end in spans:
                word = raw[start:end].decode("utf-8")
                if len(word) < 2 or not WORD.match(word):
                    continue
                pieces = [piece for piece in tokenizer.tokenize(word) if piece.text.strip()]
                if len(pieces) > 1:
                    boosts[word] += 1
            for (left, _), (_, right) in zip(spans, spans[1:]):
                joined = raw[left:right].decode("utf-8")
                if WORD.match(joined):
                    penalties[joined] += 1
    finally:
        tokenizer.close()
    # A penalty only applies when the base lexicon actually has the joined form.
    penalties = Counter({word: count for word, count in penalties.items() if word in lexicon_words})
    return boosts, penalties


def apply_signals(scores: dict[str, int], boosts: Counter, penalties: Counter, args) -> dict[str, int]:
    out = dict(scores)
    for word in penalties:
        out[word] = 0
    for word in boosts:
        base = out.get(word)
        if base is None:
            base = score_word(word, args, None, 1.0)
        out[word] = min(int(args.cap), max(0, base) + args.dev_boost)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--version", default="0.1.0")
    parser.add_argument("--base-score", type=float, default=5.0)
    parser.add_argument("--freq-weight", type=float, default=2.0)
    parser.add_argument("--length-weight", type=float, default=20.0)
    parser.add_argument("--cap", type=float, default=400.0)
    parser.add_argument("--jmdict-base", type=float, default=5.0)
    parser.add_argument("--jmdict-length-scale", type=float, default=0.6)
    parser.add_argument("--jmdict-max-len", type=int, default=8)
    parser.add_argument("--term-min-freq", type=int, default=5)
    parser.add_argument("--term-max-len", type=int, default=8)
    parser.add_argument("--term-length-scale", type=float, default=0.4)
    parser.add_argument("--terms", type=Path, default=None)
    parser.add_argument("--dev-boost", type=float, default=10.0)
    parser.add_argument("--no-dev-signals", action="store_true")
    parser.add_argument("--jmdict", type=Path, default=None)
    args = parser.parse_args(argv)

    train = Path(_paths.TAG_ROOT / "raw" / "ud_japanese_gsd" / "ja_gsd-ud-train.conllu")
    if not train.is_file():
        raise SystemExit(f"missing training split: {train}; run tools/fetch_corpus.py")
    counts, texts = parse_conllu(train)
    print(f"train_words\t{len(counts)}\ttrain_sentences\t{len(texts)}")

    jmdict: set[str] = set()
    jmdict_path = args.jmdict
    if jmdict_path is None:
        jmdict_path = _paths.TAG_ROOT / "raw" / "jmdict" / "JMdict_e.gz"
    if jmdict_path.is_file():
        jmdict = jmdict_words(jmdict_path)
        print(f"jmdict_words\t{len(jmdict)}")
    else:
        print(f"jmdict\tskipped (no {jmdict_path})")

    terms_path = args.terms or (_paths.TAG_ROOT / "clean" / "wikipedia-ja.terms.tsv")
    terms: list[tuple[str, int]] = []
    if terms_path.is_file():
        terms = read_terms(terms_path)
        print(f"wiki_terms\t{len(terms)}")
    else:
        print(f"wiki_terms\tskipped (no {terms_path}; run tools/mine_wikipedia_terms.py)")

    scores = build_lexicon(counts, jmdict, args, terms)
    print(f"base_entries\t{len(scores)}")

    if args.no_dev_signals:
        boosts: Counter = Counter()
        penalties: Counter = Counter()
    else:
        with tempfile.TemporaryDirectory(prefix="nexaloid-ja-") as scratch:
            scratch_lexicon = Path(scratch) / "lexicon.tsv"
            scratch_pack = Path(scratch) / "pack"
            write_lexicon(scores, scratch_lexicon)
            build_pack(scratch_lexicon, scratch_pack, "0.0.0-scratch", args)
            boosts, penalties = mine_signals(scratch_pack, args, set(scores))
        print(f"dev_boosts\t{len(boosts)}\tdev_penalties\t{len(penalties)}")

    final = apply_signals(scores, boosts, penalties, args)
    lexicon = _paths.DERIVED / "ja_lexicon.tsv"
    write_lexicon(final, lexicon)
    print(f"lexicon\t{len(final)}\t{lexicon}")

    _paths.PACK_DIR.mkdir(parents=True, exist_ok=True)
    build_pack(lexicon, _paths.PACK_DIR, args.version, args)

    pack_json = json.loads((_paths.PACK_DIR / "pack.json").read_text(encoding="utf-8"))
    manifest = {
        "schema": "nexaloid.language_pack.manifest.v1",
        "tag": _paths.TAG,
        "version": args.version,
        "pack": pack_json,
        "lexicon": {
            "path": str(lexicon.relative_to(_paths.ROOT).as_posix()),
            "entries": len(final),
            "sha256": hashlib.sha256(lexicon.read_bytes()).hexdigest(),
            "scoring": {
                "base": args.base_score,
                "freq_weight": args.freq_weight,
                "length_weight": args.length_weight,
                "cap": args.cap,
                "jmdict_base": args.jmdict_base,
                "jmdict_length_scale": args.jmdict_length_scale,
                "jmdict_max_len": args.jmdict_max_len,
                "term_min_freq": args.term_min_freq,
                "term_max_len": args.term_max_len,
                "term_length_scale": args.term_length_scale,
                "dev_boost": args.dev_boost,
            },
        },
        "gold": {
            split: {
                "path": f"data/languages/ja/gold/{split}.jsonl",
                "sha256": hashlib.sha256((_paths.GOLD_DIR / f"{split}.jsonl").read_bytes()).hexdigest(),
            }
            for split in ("dev", "test")
        },
    }
    manifest_path = _paths.PACK_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"pack\t{_paths.PACK_DIR}\tversion={args.version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
