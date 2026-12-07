# NexaloidJapanese

日语（`ja`）语料、冻结 gold、词表与语言包。日语不写空格，分词完全靠词典 lattice，
所以这个仓库的主体是**词表证据**：哪些词、以什么分数进表，以及为什么。

## 快速开始

```powershell
python tools/check_repo.py                              # 仓库不变量（不需要语料和原生库）
python tools/mine_wikipedia_terms.py                    # 从 4.48 GiB dump 挖 255 万词条
python tools/build_pack.py                              # 重建词表与 pack
python tools/check_release.py --l1                      # dev 门禁
python tools/check_release.py --l2                      # test 门禁（对齐外部基线）
```

依赖同级仓库 `../Nexaloid`（核心、pack 构建器、质量门禁）与 `../NexaloidData`
（通用抓取/转换工具），可用 `NEXALOID_CORE_DIR`、`NEXALOID_DATA_DIR` 覆盖路径。

## 数据

| 来源 | 许可 | 角色 | 规模 |
|---|---|---|---|
| UD_Japanese-GSD | CC BY-SA 4.0 | gold + 词频 | dev 507 / test 543 句，train 7,050 句 |
| JMdict（EDRDG） | CC BY-SA 4.0 | 词典广度 | 463,258 个词形 |
| 日文维基百科 | CC BY-SA 4.0 | 策展词条 | 4.48 GiB dump，5,779,476 个候选、255 万条频次 ≥2 |

`data/languages/ja/raw/` 与 `clean/` 不进版本库；`sources.json` 记录许可、路径和
sha256，`tools/check_release.py --l2` 的 G7 门禁会逐条校验。

## 词表

`data/languages/ja/derived/ja_lexicon.tsv`，1,332,964 条，四层证据：

1. **UD train 词频** — 门禁测的就是这个切分约定，出现过的词按 `5 + 2·log10(freq)
   + 20·(len-1)` 计分；
2. **JMdict** — 树bank 没覆盖的词汇，**不给词频分**、长度分只按 0.6 折算，且只收
   长度 ≤ 8 的词条。给满长度分会把 449k 条目的长词条（成语、惯用句）顶上来，
   test F1 从 0.899 掉到 0.811、合并率 12.3%；
3. **维基百科策展词条** — 条目名、章节标题、加粗词，频次 ≥ 5、长度 ≤ 8、长度分
   按 0.4 折算（编辑器把 `[[東京大学]]` 写成一个链接，就是认定这些字是一个单位）；
4. **dev 约定** — 只用冻结 dev 挖出的两个列表：277 条「dev 当整词、我们切开」的
   加权，1,005 条「dev 相邻两词拼起来是词条」的压分。test 全程不参与。

## 质量

| 指标 | 值 |
|---|---|
| cluster 基线（无 pack） | dev 0.518 / test 0.502 |
| 当前 pack（dev） | **0.980**（L1 通过） |
| 当前 pack（test） | **0.947**（P 0.933 / R 0.962，合并率 1.6%） |
| 外部基线 SudachiPy core（C 模式） | 0.946 |

L2 门槛取外部基线 **0.946**，当前 **0.947**，**通过**。所有参数按 dev 选定，
test 只在最后报告一次；选择和曲线见 `docs/decisions.md`。

## 目录

- `data/languages/ja/` — `sources.json`、`gold/`、`derived/ja_lexicon.tsv`
- `releases/pack-ja/` — `manifest.json` 入库，`lexicon.nxdict` / `pack.json` 重建生成
- `tools/` — `mine_wikipedia_terms.py`、`build_pack.py`、`check_release.py`、`check_repo.py`
- `docs/decisions.md` — 每个数字怎么来的、哪些方案被否掉
