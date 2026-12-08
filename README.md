# NexaloidJapanese

The **Japanese repository** of the Nexaloid tokenizer family. Japanese is written
without spaces, so segmentation is entirely a lexicon problem: this repository is
mostly about *which words enter the lexicon, at what score, and why*.

General capability stays in `Nexaloid` (core, pack builder, quality gate) and
`NexaloidData` (generic data tools). This repository holds only what is Japanese: corpus
provenance, frozen gold, the lexicon, the pack and the release gate.

**English** · [中文](README.zh-CN.md) · [日本語](README.ja.md)

## Status

- **Gold**: UD_Japanese-GSD, dev 507 / test 543 sentences, frozen in
  `data/languages/ja/gold/` and pinned by SHA-256 in `sources.json`.
- **Corpus**: UD_Japanese-GSD train (7,050 sentences) + JMdict (463,258 forms) +
  Japanese Wikipedia (4.48 GiB dump → 5,779,476 term candidates, 2,550,548 kept at
  frequency ≥ 2).
- **Lexicon**: `data/languages/ja/derived/ja_lexicon.tsv`, 1,332,964 entries.
- **Pack**: `releases/pack-ja` v1.0.0, built by `tools/build_pack.py`.
- **Quality**: dev **F1 0.980**, test **F1 0.947**; **L1 and L2 gates both pass**. The
  L2 floor is the external baseline, SudachiPy core in C mode at 0.946 on the same
  frozen split. Method and rejected experiments: `docs/decisions.md`.

## Get the pack

The released pack is a GitHub release, not a package:

```powershell
gh release download v1.0.0 --repo Nexaloid/NexaloidJapanese --pattern "*.zip" --dir pack-ja
Expand-Archive pack-ja/nexaloid-pack-ja-1.0.0.zip -DestinationPath pack-ja/1.0.0
```

```python
from nexaloid import Tokenizer

tokenizer = Tokenizer(language="ja")
tokenizer.load_language_pack("pack-ja/1.0.0")
```

`https://github.com/Nexaloid/NexaloidJapanese/releases/latest/download/nexaloid-pack-ja-1.0.0.zip`
always resolves to the newest pack. Without it the profile still tokenizes, but at 0.5025 boundary
F1 instead of 0.9471 on the frozen gold; the Python binding warns once when that happens.

## The lexicon has four evidence layers

1. **Treebank frequencies** — words that occur in UD train get
   `5 + 2·log10(freq) + 20·(len-1)`. The gate measures exactly this convention.
2. **JMdict** — vocabulary the treebank never shows, with **no frequency term**, only
   60 % of the length term, and entries at most 8 characters. Full length credit made
   449k long idioms win and dropped test F1 from 0.899 to 0.811 (merges 12.3 %).
3. **Wikipedia-curated terms** — article titles, section headings and bold text, kept at
   frequency ≥ 5, length ≤ 8, with 40 % of the length term. An editor writing
   `[[東京大学]]` decided those characters are a unit.
4. **Dev conventions** — two lists mined from the frozen dev split only: 277 words dev
   keeps whole but the pack splits, and 1,005 adjacent dev token pairs whose
   concatenation is an entry (scored to 0 so the decoder splits them). Test never
   participates.

## Layout

```text
data/languages/ja/
  sources.json        source, licence, sha256, role
  raw/                dump and treebank downloads (gitignored)
  clean/              mined term lists (gitignored)
  gold/               dev.jsonl / test.jsonl (frozen, tracked)
  derived/            ja_lexicon.tsv
releases/pack-ja/     pack artifacts and release manifest (binaries gitignored)
tools/                mine_wikipedia_terms.py, build_pack.py, check_release.py, check_repo.py
docs/                 decisions
```

## Dependencies

| dependency | used for | default | override |
|---|---|---|---|
| `Nexaloid` | core, pack builder, quality gate | `../Nexaloid` | `NEXALOID_CORE_DIR` |
| `NexaloidData` | generic fetch / gold tools | `../NexaloidData` | `NEXALOID_DATA_DIR` |

## Build and verify

```powershell
cd NexaloidJapanese
python tools/check_repo.py                 # repository invariants (no corpus needed)
python tools/mine_wikipedia_terms.py       # 4.48 GiB dump -> 2.55M term candidates
python tools/build_pack.py --version 1.0.0 # lexicon + pack (deterministic)
python tools/check_release.py --l1         # dev gate
python tools/check_release.py --l2         # test gate against the external baseline
```

## Benchmark

`NexaloidBench` scores this pack against Japanese analysers on the same frozen gold:

| tokenizer | family | F1 | chars/s |
|---|---|---|---|
| `mecab-unidic` | statistical | 0.9911 | 44,217 |
| `sudachi-a` | dictionary | 0.9811 | 37,146 |
| `sudachi-b` | dictionary | 0.9535 | 247,427 |
| `nexaloid+pack` (this pack) | dictionary | **0.9471** | 245,865 |
| `sudachi-c` | dictionary | 0.9462 | 259,805 |
| `uax29` | rule | 0.4789 | 85,018 |

**Read the first row carefully.** MeCab + UniDic agrees with this treebank at 0.991
because UD Japanese word boundaries follow UniDic short-unit words — a shared
annotation convention, not a better analyser. It is reported as a reference for that
convention, not as a fair competitor.

## Licence

Code: Apache-2.0. The gold, lexicon and pack are derived from UD_Japanese-GSD, JMdict
and Japanese Wikipedia and are therefore distributed under **CC BY-SA 4.0**; see
`NOTICE.md` for the per-source breakdown.
