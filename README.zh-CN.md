# NexaloidJapanese

Nexaloid 分词家族的**日文专属仓库**。日语不写空格，分词完全取决于词典，所以这个仓库
的主体是**词表证据**：哪些词、以什么分数进表，以及为什么。

通用能力留在 `Nexaloid`（核心、语言包构建器、质量门禁）和 `NexaloidData`（通用数据
工具）；本仓库只放日文专属的部分：语料来源、冻结 gold、词表、语言包与发布门禁。

[English](README.md) · **中文** · [日本語](README.ja.md)

## 状态

- **gold**：UD_Japanese-GSD，dev 507 / test 543 句，冻结在 `data/languages/ja/gold/`，
  SHA-256 钉在 `sources.json`。
- **语料**：UD_Japanese-GSD train（7,050 句）+ JMdict（463,258 个词形）+ 日文维基百科
  （4.48 GiB dump → 5,779,476 个候选、频次 ≥2 的 2,550,548 条）。
- **词表**：`data/languages/ja/derived/ja_lexicon.tsv`，1,332,964 条。
- **语言包**：`releases/pack-ja` v1.0.0，由 `tools/build_pack.py` 生成。
- **质量**：dev **F1 0.980**、test **F1 0.947**，**L1 与 L2 门禁均通过**。L2 门槛是
  外部基线——SudachiPy core 的 C 模式在同一冻结划分上的 0.946。方法与已否决实验见
  `docs/decisions.md`。

## 获取语言包

发布的语言包是 GitHub release，不是包管理器里的包：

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
永远指向最新语言包。不带包也能分词，但在冻结金标上是 0.5025 而不是 0.9471 的边界 F1；Python 绑定遇到这种情况会警告一次。

## 词表有四层证据

1. **树库词频**：UD train 出现过的词按 `5 + 2·log10(freq) + 20·(len-1)` 计分，门禁
   测的就是这个切分约定。
2. **JMdict**：树库没覆盖的词汇，**不给词频分**，长度分只按 60% 折算，且只收长度
   ≤8 的词条。给满长度分会把 44.9 万条长惯用句顶上来，test 从 0.899 掉到 0.811、
   合并率 12.3%。
3. **维基百科策展词条**：条目名、章节标题、加粗词，频次 ≥5、长度 ≤8、长度分 40%。
   编辑写下 `[[東京大学]]`，就是认定这些字是一个单位。
4. **dev 约定**：只用冻结 dev 挖出的两个列表——277 条「dev 当整词、我们切开」的加权，
   1,005 条「dev 相邻两词拼起来是词条」的压分（压到 0 让解码器切开）。test 全程不参与。

## 目录

```text
data/languages/ja/
  sources.json        来源、许可、sha256、角色
  raw/                dump 与树库下载（gitignore）
  clean/              挖出的词条候选（gitignore）
  gold/               dev.jsonl / test.jsonl（冻结，入库）
  derived/            ja_lexicon.tsv
releases/pack-ja/     语言包产物与发布 manifest（二进制 gitignore）
tools/                mine_wikipedia_terms.py、build_pack.py、check_release.py、check_repo.py
docs/                 决策记录
```

## 依赖

| 依赖 | 用途 | 默认位置 | 覆盖变量 |
|---|---|---|---|
| `Nexaloid` | 核心、语言包构建器、质量门禁 | `../Nexaloid` | `NEXALOID_CORE_DIR` |
| `NexaloidData` | 通用抓取 / gold 工具 | `../NexaloidData` | `NEXALOID_DATA_DIR` |

## 构建与验证

```powershell
cd NexaloidJapanese
python tools/check_repo.py                 # 仓库不变量（不需要语料）
python tools/mine_wikipedia_terms.py       # 4.48 GiB dump -> 255 万候选
python tools/build_pack.py --version 1.0.0 # 词表与语言包（确定性）
python tools/check_release.py --l1         # dev 门禁
python tools/check_release.py --l2         # test 门禁（对齐外部基线）
```

## 基准测评

`NexaloidBench` 在同一份冻结 gold 上把本语言包与日文分析器对比：

| 分词器 | 类别 | F1 | 字符/秒 |
|---|---|---|---|
| `mecab-unidic` | 统计 | 0.9911 | 44,217 |
| `sudachi-a` | 词典 | 0.9811 | 37,146 |
| `sudachi-b` | 词典 | 0.9535 | 247,427 |
| `nexaloid+pack`（本语言包） | 词典 | **0.9471** | 245,865 |
| `sudachi-c` | 词典 | 0.9462 | 259,805 |
| `uax29` | 规则 | 0.4789 | 85,018 |

**第一行要小心读。** MeCab + UniDic 与本树库的一致率 0.991，是因为 UD 日语的词边界
采用 UniDic 短单位词——这是**标注约定相同**，不是分析器更强。它作为该约定的参照，
而不是公平对手。

## 许可

代码 Apache-2.0。gold、词表与语言包派生自 UD_Japanese-GSD、JMdict 和日文维基百科，
因此按 **CC BY-SA 4.0** 分发；逐来源说明见 `NOTICE.md`。
