# NexaloidJapanese

Nexaloid トークナイザ群の**日本語リポジトリ**です。日本語は分かち書きをしないため、
分割は語彙の問題そのものです。したがってこのリポジトリの本体は**語彙の根拠**、つまり
「どの語を、どのスコアで、なぜ辞書に入れたか」にあります。

汎用機能は `Nexaloid`（コア、パックビルダ、品質ゲート）と `NexaloidData`（汎用データ
ツール）にあり、このリポジトリは日本語固有のものだけを持ちます。コーパスの来歴、
凍結 gold、語彙、言語パック、リリースゲートです。

[English](README.md) · [中文](README.zh-CN.md) · **日本語**

## 状態

- **gold**: UD_Japanese-GSD、dev 507 / test 543 文。`data/languages/ja/gold/` に凍結し、
  SHA-256 を `sources.json` に固定。
- **コーパス**: UD_Japanese-GSD train（7,050 文）+ JMdict（463,258 語形）+ 日本語版
  Wikipedia（4.48 GiB のダンプ → 5,779,476 候補、頻度 2 以上の 2,550,548 語）。
- **語彙**: `data/languages/ja/derived/ja_lexicon.tsv`、1,332,964 語。
- **パック**: `releases/pack-ja` v1.0.0（`tools/build_pack.py` が生成）。
- **品質**: dev **F1 0.980**、test **F1 0.947** で **L1 と L2 の両ゲートを通過**。
  L2 の下限は外部ベースライン、同じ凍結分割での SudachiPy core C モード 0.946 です。
  手法と却下した実験は `docs/decisions.md`。

## 語彙は 4 層の根拠から成る

1. **ツリーバンク頻度** — UD train に現れる語を `5 + 2·log10(freq) + 20·(len-1)` で
   採点。ゲートが測るのはまさにこの分割規約です。
2. **JMdict** — ツリーバンクに無い語彙。**頻度項なし**、長さ項は 60 %、長さ 8 文字
   以下に限定。長さ項を満額にすると 44.9 万の長い慣用句が勝ち、test は 0.899 から
   0.811 に落ち、併合率は 12.3 % になりました。
3. **Wikipedia 由来の語** — 記事名・節見出し・太字。頻度 2 以上、長さ 8 以下、長さ項
   40 %。編集者が `[[東京大学]]` と書いたことは、その文字列を 1 単位と見なした証拠です。
4. **dev の規約** — 凍結 dev からのみ抽出した 2 つのリスト。dev が 1 語として扱うのに
   パックが分割する 277 語への加点と、隣接する dev トークン 2 つを連結すると語彙に
   なる 1,005 組への減点（0 点にして分割させる）。test は一切使いません。

## 構成

```text
data/languages/ja/
  sources.json        出典、ライセンス、sha256、役割
  raw/                ダンプとツリーバンク（gitignore）
  clean/              抽出した語候補（gitignore）
  gold/               dev.jsonl / test.jsonl（凍結、追跡）
  derived/            ja_lexicon.tsv
releases/pack-ja/     パック成果物とリリース manifest（バイナリは gitignore）
tools/                mine_wikipedia_terms.py、build_pack.py、check_release.py、check_repo.py
docs/                 意思決定の記録
```

## 依存

| 依存 | 用途 | 既定の場所 | 上書き |
|---|---|---|---|
| `Nexaloid` | コア、パックビルダ、品質ゲート | `../Nexaloid` | `NEXALOID_CORE_DIR` |
| `NexaloidData` | 汎用の取得・gold ツール | `../NexaloidData` | `NEXALOID_DATA_DIR` |

## ビルドと検証

```powershell
cd NexaloidJapanese
python tools/check_repo.py                 # リポジトリ不変条件（コーパス不要）
python tools/mine_wikipedia_terms.py       # 4.48 GiB ダンプ -> 255 万候補
python tools/build_pack.py --version 1.0.0 # 語彙と言語パック（決定的）
python tools/check_release.py --l1         # dev ゲート
python tools/check_release.py --l2         # test ゲート（外部ベースライン基準）
```

## ベンチマーク

`NexaloidBench` は同じ凍結 gold で本パックと日本語解析器を比較します。

| トークナイザ | 分類 | F1 | 文字/秒 |
|---|---|---|---|
| `mecab-unidic` | 統計 | 0.9911 | 44,217 |
| `sudachi-a` | 辞書 | 0.9811 | 37,146 |
| `sudachi-b` | 辞書 | 0.9535 | 247,427 |
| `nexaloid+pack`（本パック） | 辞書 | **0.9471** | 245,865 |
| `sudachi-c` | 辞書 | 0.9462 | 259,805 |
| `uax29` | 規則 | 0.4789 | 85,018 |

**1 行目は慎重に読んでください。** MeCab + UniDic が 0.991 で一致するのは、UD 日本語の
語境界が UniDic の短単位語に従っているためで、解析器が優れているからではありません。
これはその規約の参照値であり、公平な競争相手ではありません。

## ライセンス

コードは Apache-2.0。gold、語彙、パックは UD_Japanese-GSD、JMdict、日本語版 Wikipedia
から派生するため **CC BY-SA 4.0** で配布します。出典ごとの内訳は `NOTICE.md` を参照。
