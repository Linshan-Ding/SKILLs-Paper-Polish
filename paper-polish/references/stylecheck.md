# 文体机检 stylecheck.py 与语料校准 style_baseline.py

两个脚本在 `scripts/` 下，直接运行：`stylecheck.py` 对任意 `.tex` / `.md` / `.txt` 跑 18 项文体检查（项号 14–27 与 30–33；28–29 是
两组流水线 `check.py` 的投稿包与匿名稿项，`check.py` 直接 `from stylecheck import run_style_checks`），`style_baseline.py` 从目标刊物
已发表论文统计阈值、词表与连字符拼法。稿件技能把两者拷进项目的 `paper_assets/scripts/`；要自己放到别处时放在同一目录：
`style_baseline.py` 从 `stylecheck.py` 导入词表。下面命令里的 `stylecheck.py` 写成它的实际路径。

## 用法

```
python stylecheck.py sections/*.tex                       # 每个分节文件单独计数（连接词、密度按文件，对冲按文件里的每个 \section）
python stylecheck.py paper/zh-draft.tex --zh              # 中文；不加 --zh 时 CJK 占比 >30% 自动识别
python stylecheck.py draft.md notes.txt                   # Markdown / 纯文本：标题按节处理，表格、注释、引用块与代码不计入正文
python stylecheck.py sections/*.tex --baseline style_baseline.json
python stylecheck.py sections/*.tex --method-name FeasiSched   # 唯一允许的 CamelCase 自造名（方法总名）
python stylecheck.py sections/*.tex --outline-dir notes   # 把反向大纲 reverse-outline.md 写进 notes/；不给就只报段数、不写文件
python stylecheck.py sections/*.tex --display-style cited # 带编号公式按引用式体例检查（项 32）；默认 sentence（句内式）
python stylecheck.py response.md --genre rebuttal         # 回复信（cover letter 用 --genre letter）：项 17 的礼节与让步句降为 note
python style_baseline.py --corpus ~/venue-papers          # 2–3 篇目标刊物论文（.tex/.txt）→ style_baseline.json
```

引用与交叉引用命令的参数不算正文：`\cite` 一族（`\citep[see][p.~3]{...}`、`\citeauthor`、biblatex 的 `\parencite` 等）、
`\ref` / `\eqref` / `\autoref` / `\cref` / `\Cref` / `\crefrange` / `\pageref`、`\hyperref[标签]{文字}` 的标签。标签与文献键里
的冒号（`fig:conv`、`DBLP:conf/...`）不会被当成句中冒号。

退出码：有 FAIL 为 1。合法例外在该行加 `% style-exempt` 注释，Markdown 里写 `<!-- style-exempt -->`（数学与
伪代码里的分号冒号、引用他人原文、术语首次定义的强调、必须保留的符号）。待补事实占位（`〔待补事实：…〕`、
`[FACT NEEDED: …]`）不算正文。

## Markdown 与纯文本怎么读

`.md` 与 `.txt` 先转成检查器认得的 LaTeX 子集，行号不变：

| 构造 | 处理 |
|---|---|
| `#` 标题 | 出现两次以上的最浅一级算节，更深的算小节，其上单独一个文档标题不计。方法、实验、问题节因此接受项 25，引言与结论因此被项 33 识别，“摘要”或 “Abstract” 一节接受项 22 |
| 管道表格 | 不计入正文，单元格里的分号、冒号、加粗不报；表内的箭头仍按项 31 报出 |
| `>` 引用块 | 视为引文（他人原文、审稿意见、状态行），不计入正文 |
| 围栏代码、行内代码、HTML 注释、YAML 头、分隔线 | 不计入正文 |
| `[文字](链接)` | 只留文字 |
| 字面的 `%` | 照常计入正文，不会被当成 LaTeX 注释吞掉该行其后的内容 |
| `**加粗**`、`*斜体*` | 句中强调（项 21） |

标题在早先的版本里被直接丢弃，项 22、25、33 在 Markdown 上从不触发。以前能通过的 Markdown 稿件现在可能新报这三项。

## 项 17：防御性写作怎么查

规则与改法在 `style-rules.md` 第 3 节，修正流程在 `polish-protocol.md` 第 6 节。脚本按句检查，报告里的名字与判定：

| 报告里的名字 | 查什么 | 判定 |
|---|---|---|
| `N hedges in section '…'` | 对冲词（`HEDGES` / `ZH_HEDGES`）按 `\section` 计数，标题之前的部分（摘要）单独算一节 | 超过 `hedges` 即 FAIL |
| `stacked hedge` | 一句里情态词（may / might / could）加软化词（possibly、potentially、to some extent、seems to、we believe 等），或两个软化词；中文一句里两个对冲词 | FAIL |
| `vague qualifier` | in some cases、under certain / mild conditions、to a large extent；在某些情况下、在一定条件下、在适当条件下 | 同一句没有数字、行内公式、引用或交叉引用、附录、例子（e.g. / such as / 例如）时 FAIL；紧跟 where / when / with 等点名条件的不报 |
| `meta-comment`、`pre-emptive defence`、`apology or excuse` | `DEFENSIVE` / `ZH_DEFENSIVE` 里的句式 | FAIL；`--genre rebuttal/letter` 下 note |
| `disclaimer`、`scope caveat` | 免责、范围声明与后续工作 | 局限区外 FAIL，局限区内 note；文件里没有任何节标题时 note；`--genre rebuttal/letter` 下不查 |
| `novelty hedge … times outside the abstract` | to the best of our knowledge、as far as we know；据我们所知 | 摘要区之外全稿合计两次及以上 FAIL（只在 `--genre paper`） |

- **局限区**：标题匹配 `LIMIT_TITLE`（limitation、conclusion、discussion、future、threat、outlook、scope；局限、不足、
  结论、讨论、展望、未来、研究边界、适用范围）的节与小节，范围到下一个同级或更高级标题；`\paragraph{Limitations}`
  引导段到空行为止；文件名匹配时整个文件都算。**摘要区**：`abstract` 环境、标题为 Abstract 或"摘要"的节、
  文件名含 abstract 或"摘要"。Markdown 的标题先转成 `\section` / `\subsection`，规则相同。
- 带 `% style-exempt` 的行既不逐句检查，也不计入对冲预算。行号是句子开始的那一行。
- 中文对冲词表不计"尽可能""不可能""所有可能的""可能性""大概率"这类不表示推测的用法。

旧版只查对冲预算与堆叠，预算按整个文件计。现在预算按节计，单文件的整篇稿件反而更宽；对冲词表补了 possibly、
perhaps、potentially、somewhat、seems / appears to、we believe 与"也许、大概、似乎"，并新增其余七类检查，所以以前
能通过的稿件可能新报项 17。

## 项目一览

| 项 | 查什么 | 判定 |
|---|---|---|
| 14 | 散文分号 | FAIL |
| 15 | 句首连接词与提示词（Moreover / Note that / Importantly …）每节预算 | FAIL |
| 16 | 禁用句式（it is worth noting / leverage / delve …） | FAIL |
| 17 | 防御性写作：对冲预算（按节）与堆叠、不可判定的限定、元评论、预先辩护、道歉与借口、局限节外的免责与范围声明、摘要外重复的新颖性对冲 | FAIL；局限节内的免责与范围声明 note；`--genre rebuttal/letter` 下礼节与让步句 note |
| 18 | 命名与缩写预算、效果形容词造名、修饰词链 | FAIL / note |
| 19 | 句中冒号 | FAIL |
| 20 | 破折号插入语（数字范围 `20--50` 与引用范围 `\eqref{a}--\eqref{b}` 不算） | FAIL |
| 21 | 句中加粗与斜体、`\paragraph` 预算 | FAIL |
| 22 | 摘要单段 | FAIL |
| 23 | 句长变异系数、三连排比 | FAIL |
| 24 | 强化副词、泛动词、抽象名词密度 | FAIL |
| 25 | 段落具体性、段尾小结句 | FAIL |
| 26 | 簇引用 | FAIL |
| 27 | 反向大纲 | note（给了 `--outline-dir` 才写出文件；`run_style_checks(root=None)` 同样只报段数） |
| 30 | 词汇语域的两头：生僻词，口语词与缩约形式（表内词逐个报出并给替换；目标刊物语料用过的放行）；", so" 分句密度 | 生僻词、口语词各自每个文件 >2 FAIL，否则 note；", so" 只给 note |
| 31 | 正文与表头的箭头、运算符、`±` 误用、`~`；连字符链、前缀连字符、连字符密度；CamelCase 自造名；中文正文里包住汉字的 ASCII 直引号、汉字旁的半角 `, ; :` | 箭头/运算符/连字符链/多于一个 CamelCase 名/中文直引号 FAIL，其余 note |
| 32 | 段落式证明（>120 词无 display）、证明内行内关系链、正文行内 ≥3 关系链、无依据的多行推导；`--display-style cited` 时另查带编号公式：行末标点、公式前的句子未以句号结束或未引用该公式、公式后以小写词续写 | 无依据的多行推导 note，其余 FAIL |
| 33 | 枚举标签组数、总结段与路线图段位置、括号与 i.e./e.g. 密度、正文列表数 | 前两者 FAIL，其余 note |

## 阈值（内置默认值；`style_baseline.json` 存在时按语料 ±20% 覆盖）

| 键 | 默认 | 含义 | 语料覆盖 |
|---|---|---|---|
| `connectives` | 2 | 每节句首连接词与提示词上限 | 是（×1.2，不低于 1） |
| `hedges` | 2 | 每节（`\section`）对冲词上限；堆叠对冲无论多少都 FAIL | 否 |
| `triplets` | 2 | 每节"X, Y, and Z"三连排比上限 | 否 |
| `paragraph_leads` | 4 | 每节 `\paragraph{}` 引导词上限 | 否 |
| `sent_cv_min` | 0.35 | 句长变异系数下限（节内句数 ≥8 才算） | 是（×0.8） |
| `intensifier_per_k` | 3.0 | 强化副词每千词上限（命中 ≥3 才判） | 是 |
| `generic_verb_per_k` | 6.0 | 泛动词每千词上限 | 是 |
| `abstract_noun_per_k` | 8.0 | 抽象名词每千词上限 | 是 |
| `cluster` | 4 | 一处引用的键数上限 | 否 |
| `acronym_min_uses` | 10 | 方法总名之外的自造缩写最少使用次数 | 否 |
| `self_acronyms` | 1 | 免费的自造缩写个数（方法总名） | 否 |
| `obscure` | 2 | 每节生僻词命中数，超过即 FAIL | 词表随语料放行 |
| `colloquial` | 2 | 每个文件口语词与缩约形式命中数，超过即 FAIL | 词表随语料放行 |
| `so_clause_per_k` | 3.0 | ", so" 因果分句每千词上限（命中 ≥5 才判，note） | 否 |
| `hyphen_per_k` | 25.0 | 连字符复合词每千词上限（note） | 拼法随语料放行 |
| `paren_per_100` | 1.5 | 散文括号每百词上限（note） | 否 |
| `ie_eg` | 4 | 每节 i.e./e.g./etc. 上限（note） | 否 |
| `enum_groups` | 1 | 每节枚举标签组数上限 | 否 |
| `lists` | 1 | 每节正文列表数上限（note） | 否 |
| `proof_words` | 120 | 证明超过此词数而无 display 数学即 FAIL | 否 |
| `camel_names` | 1 | 允许的 CamelCase 自造名个数（方法总名） | 否 |

词表（英文连接词、禁用句式、对冲、防御性句式 `DEFENSIVE`、强化副词、泛动词、抽象名词、效果形容词、生僻词
替换表、口语词替换表 `COLLOQUIAL`、固定连字符短语、前缀实拼表、CamelCase 白名单、总结与路线图开头；中文对应表）在脚本顶部，按领域增删后把改动记进
交付说明。`style_baseline.json` 的 `vocabulary`（语料里出现 ≥2 次的词）与 `hyphenated`（语料里的连字符
拼法）让项 30、31 按目标刊物的真实用法放行。缩写白名单 `COMMON_ACRONYMS` 收组合优化与机器学习两个方向的通用缩写，
名单里的缩写不占自造缩写预算；`CAMEL_OK` 收常见工具、模型与数据集的 CamelCase 名。

基线里的 `sent_cv`、三类词汇密度、连接词率会覆盖默认阈值；`sent_mean`、`para_mean_sentences`、
`acronyms_defined` 供起草与润色时对照。有作者自己的已发表稿件时同法提取"作者基线"，稿件向作者靠。
