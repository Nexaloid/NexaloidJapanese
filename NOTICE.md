# 版权与归属

本仓库自身以 Apache-2.0 发布（见 `LICENSE`）。**数据不是**：语料与词表保留各自
来源的许可。

## 随包分发的内容

| 内容 | 来源 | 许可 |
|---|---|---|
| `data/languages/ja/gold/*.jsonl` | UD_Japanese-GSD | CC BY-SA 4.0 |
| `data/languages/ja/derived/ja_lexicon.tsv` | 由 UD_Japanese-GSD、JMdict 与日文维基百科派生 | CC BY-SA 4.0 |
| `releases/pack-ja/lexicon.nxdict` | 同上（重建产物） | CC BY-SA 4.0 |

再分发以上内容时必须保留署名与相同许可（CC BY-SA 4.0），并注明改动。

## 仅作工具/参照，不随包分发

- **JMdict**（EDRDG，CC BY-SA 4.0）：`raw/` 下的原始下载不进版本库，只有从中
  抽取的词形进入词表。
- **日文维基百科**（CC BY-SA 4.0）：`raw/wikipedia/` 下的 4.48 GiB dump 不入库；
  从中抽取的策展词条进入词表，因此词表整体按 CC BY-SA 4.0 再分发。
- **SudachiPy / SudachiDict core**（Apache-2.0）：只用来测外部基线（test 0.946）
  和做对照实验；没有分发其模型，也没有把它的词汇加入词表（实验证明有害，
  见 `docs/decisions.md`）。
- **UD_Japanese-GSD** 原始 CoNLL-U：`raw/` 下，不入库；gold 由它转换而来。
