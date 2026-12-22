# 文体机检 `stylecheck.py` 与对照范围 `style_baseline.py`

两个脚本在 `scripts/` 下，直接运行；下面命令里的 `stylecheck.py` 写成它的实际路径。写稿技能把它们连同 `baselines/` 拷进项目的
`paper_assets/scripts/`，`check.py` 导入同一份。

## 用法

```
python stylecheck.py sections/*.tex                       # 几个文件当作一篇读；单独一节也行
python stylecheck.py paper/zh-draft.tex --zh              # 中文；不加 --zh 时汉字占三成以上自动识别
python stylecheck.py draft.md notes.txt                   # Markdown / 纯文本
python stylecheck.py sections/*.tex --baseline or         # 对照哪一类论文：or（运筹与制造）、ml、general（默认）、或一个文件
python stylecheck.py sections/*.tex --method-name FeasiSched   # 唯一允许的 CamelCase 自造名（方法总名）
python stylecheck.py sections/*.tex --outline-dir notes   # 把反向大纲写进 notes/reverse-outline.md；不给就只报段数
python stylecheck.py sections/*.tex --display-style cited # 带编号公式按引用式体例检查；默认 sentence（句内式）
python stylecheck.py response.md --genre rebuttal         # 回复信（投稿信用 --genre letter）
python stylecheck.py sections/*.tex --all                 # 列出每一处，不只前六处
python stylecheck.py --list                               # 全部检查：名字、数什么、怎么改
```

## 怎么读报告

| 标记 | 意思 | 怎么办 |
|---|---|---|
| `FAIL` | 用户定过、正文里不留的：破折号插入语；选了引用式时的公式体例。退出码 1 | 改掉 |
| `look` | 这个习惯比十篇已发表论文里的九篇都多。给出处数、每千词的密度、已发表论文的上限与中位数、具体位置 | 先改这些；有理由保留就保留，写进“未改之处与理由” |
| `note` | 供人判断：局限节里的免责句是不是可判定条件、缩写清单、句长 | 看一眼 |
| `range` | 其余各项，括号里是已发表论文的上限 | 不用管 |

- **不追求零**。23 篇已发表的运筹与制造论文自己跑一遍，中位数是 3 条 `look`。分号、冒号、连接词清到零的稿子反而不像论文。
- **短文本按比例放宽**：允许的处数是“上限 × 千词数”向上取整，一节里出现一两处不会因为基数小而被报。
- 按严重程度排序：离上限越远越靠前。
- 中文没有实测范围，用内置限额（分号、句中冒号、直引号等为零；连接词与对冲每千字 2 处）。

合法例外在该行加 `% style-exempt`（Markdown 里写 `<!-- style-exempt -->`）：引用他人原文、术语首次定义、必须保留的符号、引文列表里的分号。
待补事实占位（`〔待补事实：…〕`、`[FACT NEEDED: …]`）不算正文。

## 不算正文的东西

数学环境、算法、表格、图题、绘图代码（tikzpicture）、参考文献、题名页；`\cite` 一族与 `\ref` 一族的参数（标签与文献键里的冒号不会被当成句中冒号）；
节标题、列表标签、关键词行。Markdown 与纯文本先转成同样的结构，行号不变：

| 构造 | 处理 |
|---|---|
| `#` 标题 | 出现两次以上的最浅一级算节，更深的算小节，其上单独一个文档标题不计 |
| 管道表格 | 不计入正文；表内的箭头仍按 `table-arrow` 报出 |
| `>` 引用块 | 引文（他人原文、审稿意见），不计入正文 |
| 围栏代码、行内代码、HTML 注释、YAML 头、分隔线 | 不计入正文 |
| `[文字](链接)` | 只留文字 |
| 字面的 `%` | 照常计入正文 |
| `**加粗**`、`*斜体*` | 句中强调 |

## 几项的判法

- **防御性写作**（`hedge` 至 `novelty-hedge`）：按句检查，规则与改法在 `style-rules.md` 第 3 节，修正流程在 `polish-protocol.md` 第 6 节。
  - `stacked-hedge`：一句里情态词（may / might / could）加软化词（possibly、potentially、seems to、we believe 等），或两个软化词；中文一句里两个对冲词。
  - `vague-qualifier`：同一句有数字、行内公式、引用、交叉引用、附录或例子时不报；紧跟 where / when / with 点名条件的不报。
  - `disclaimer`、`scope-caveat`：局限区内给 note，区外才报；文件里没有任何节标题时给 note；回复信与投稿信不查。局限区是标题含 limitation、conclusion、
    discussion、future、threat、outlook、scope 或“局限、不足、结论、讨论、展望、未来、研究边界、适用范围”的节、小节与 `\paragraph{}` 引导段，文件名含
    这些词时整个文件都算。
  - `novelty-hedge`：摘要之外全稿合计两次及以上才报。
  - 中文对冲词不计“尽可能”“不可能”“所有可能的”“可能性”“大概率”这类不表示推测的用法。
  - `--genre rebuttal` / `letter`：元评论、预先辩护、道歉降为 note。
- **`acronym`**：用得最多的一个自造缩写当作方法总名，不计；其余的用不到十次就报。通用缩写（组合优化与机器学习两个方向）在 `COMMON_ACRONYMS` 里，不占。
- **`empty-paragraph`**：只查方法、实验、问题与结果节，三十词（中文六十字）以上的段落里没有数字、公式、引用、交叉引用或例子。
- **`obscure-word`、`colloquial-word`、`hyphen-chain`**：一成以上已发表论文用过的词与拼法放行；branch-and-bound 一类固定名称在 `HYPHEN_OK` 里。
- **`relation-chain`**：一个行内公式里三个以上关系式（证明里两个以上）。
- **反向大纲**：每段首句连成一页，自上而下读，要能自己讲得通。

## 对照范围从哪来

`baselines/` 里三份，用 `style_baseline.py` 量出：`or`（运筹与制造 23 篇，2020–2026）、`ml`（NeurIPS、ICML、ICLR 与 Nature Machine Intelligence 26 篇，
2017–2022）、`general`（两类合计 49 篇）。每份记下各项每千词的中位数与十篇里第九篇的值、句长、以及放行的词表；不含论文原文。

对照目标刊物或作者自己的旧稿：

```
python style_baseline.py --corpus paper_assets/style_corpus --about "12 papers of the target journal"
```

目录里每篇论文一个 `.tex` / `.txt` 文件或一个源码文件夹（`\input` 会展开；只当文本读，不编译）。产出的 `style_baseline.json` 放在脚本旁边就自动生效。
**十篇以上**才量得出可靠的上限；只有两三篇时，上限就是其中最多的那一篇，当参考看。
