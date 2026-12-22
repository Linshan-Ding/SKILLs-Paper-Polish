# 学术文体与去 AI 痕迹规范（规则全文）

本文件是 `paper-polish` 的规则正本，也是 `opt-paper-*` / `ml-paper-*` 两组写稿、回复信、投稿包技能引用的
同一份规则。模式与交付格式在 SKILL.md；正例库在 `style-rewrite-examples.md`；机检脚本是 `stylecheck.py`，读法在 `stylecheck.md`。
条款后括号里的英文名是 `stylecheck.py` 报告里的检查名。

**规则与尺度**。规则说的是方向：把句子写到不需要分号、不需要冒号。尺度取自 49 篇已发表论文（运筹与制造 23 篇，机器学习 26 篇）：机检报出每个
习惯每千词多少处、在这些论文里排在哪，超过十篇里的九篇才列为先改之处。所以目标不是把每一项清到零，那样反而不像论文。唯一的例外是破折号：
用户定过正文不用，机检照拦。

顶刊评审对文体敏感，机器写作的默认习惯会显著降低稿件可信度。它有两层。**表层**是标点与词汇指纹：
连接词链、分号、句中冒号、破折号插入语、突然加粗、造词与缩写通胀、等长句、三连排比、强化副词、
分段摘要。**深层**是内容空洞：面向泛读者解释常识、段落里没有一个具体物、只报结果不给因果、引用成簇
不评价。表层靠纪律与机检拦，深层靠"事实清单先行"与读者模型。

**执行时机**：写稿时本规范在**起草时即生效**——每节动笔前先过一遍本规范与正例库，每写完一节立即跑
`stylecheck.py`，列为 `look` 的当场改；修订轮的文体审读只是 final sweep。润色已有文本时，先跑机检拿基线报告，
改完复跑，破折号清零，`look` 逐条改掉或写明保留的理由。起草时就写成合规文风的成本远低于事后清理，事后清理往往只改表面。

## 1. 表层纪律：标点、强调、命名、节奏

- **连接词纪律**（`connective`）：句首显式连接词（Moreover / Furthermore / Additionally / In addition / Notably /
  Consequently / Specifically / Overall / Meanwhile / Nevertheless / 句首的 Thus；中文"此外/而且/另外/
  首先/其次/最后/总之/与此同时"）全文限量，口径为**句首（段首或句号后）出现才计数**；已发表论文每千词 2 处上下，十篇里九篇不超过 4 处。
  删掉后语义不变的连接词一律删。"值得注意的是""综上所述"不在这张表里：它们直接进禁用表，出现即改。逻辑关系优先靠**内容顺序与 given-new
  衔接**（新句开头承接旧句已知信息）表达，不靠连接词标签。
- **分号纪律**（`semicolon`）：正文散文**能不用就不用**——拆成短句或重组。已发表论文每千词 1 处上下，超过 3 处就显眼。豁免：数学环境、算法伪代码、参考文献
  （豁免处加 `% style-exempt` 注释便于核查）。
- **冒号纪律**（`colon`）：正文散文**句中少用冒号**。行尾引出显示公式、列表或算法伪代码的冒号不计
  （中文"："同）。已发表论文每千词 2 处上下，十篇里九篇不超过 6 处（机器学习 3 处）。"three components: A, B, and C" 改写为完整句子逐个展开。
- **破折号纪律**（`dash`，机检拦）：正文散文**不用破折号**（`---`、`—`、两侧带空格的 `--`；中文"——"）。插入语改成
  从句或拆成独立句；数字范围 `20--50` 不受限。
- **强调纪律**（`bold`、`italic`、`run-in-heading`）：**句中不加粗、不斜体强调**。`\textbf` 只出现在表格最优值、算法关键字与定义环境；
  术语首次定义可用一次 `\emph`。段首引导词（Setup. / 状态）一律写成 `\paragraph{Setup}`，每节
  不超过四个，不写成 `\textbf{Setup.}`——机检靠这个区分结构与强调。Markdown 文本里的 `**加粗**` 按句中
  强调计。
- **命名与缩写纪律（不造词）**（`acronym`、`coined-name`）：
  - 命名预算 = 方法总名 1 个 + **每个进消融表的机制各 1 个名字**（与贡献数对齐，通常 2–4 个），此外
    不再命名；名字首次出现处定义，此后固定用法。
  - 命名风格 = 由**既有术语组合**（以该方向 SOTA 表与相邻论文用词为准）、**描述机制**而非宣称效果
    （Efficient / Robust / Novel / Smart / Adaptive 不入名）、≤3 个词、禁"形容词堆叠 + 名词"链
    （Context-aware Hierarchical Adaptive …）；正文中机制名作**小写普通名词**使用，只有方法总名可
    专有名词化。
  - 缩写预算 = 方法总名可有 1 个缩写（≤5 字母）；子机制不起缩写，除非全文用 ≥10 次且展开 ≥3 词；
    任一句子至多 1 个自造缩写；标题不含自造缩写，摘要定义后可用 1 次。机检输出缩写清单：定义处与
    使用次数，用 ≤2 次的缩写展开后删掉。
  - 中文同理：不造"××感知/××驱动/××增强"式新词，方法名用既有术语组合。
- **禁用/替换表**（`stock-phrase`）：It is worth noting that → 直接陈述；plays a crucial/pivotal role in → 写出
  具体作用；leverage / utilize → use；delve into → examine / analyze；aims to + 动词 → 直接用该动词；
  showcase / underscore → show / highlight 且限量；In this section, we will → 删（结构自明）；
  comprehensive / novel / remarkable 无证据不用。中文：值得注意的是、综上所述、旨在、"本文所提出的"
  反复出现（>2 次）都在表内。
- **节奏与密度纪律**（`even-sentences`、`sentence-length`、`triplet`、`intensifier`、`generic-verb`、`abstract-noun`）：句长有长有短（句长变异系数
  已发表论文在 0.45 以上），平均句长 20–30 词，不要全写成十几个词的短句；三连排比（"X, Y, and Z"）每千词不超过两三处；段落不等长；**段尾不写 "This design ensures …" 式小结句**，段落以最后一个事实结束。强化副词
  （significantly / effectively / seamlessly / comprehensively / remarkably）无数字不用；泛动词
  （facilitate / enable / ensure / enhance / demonstrate）与抽象名词（framework / paradigm / mechanism /
  scheme / module）限密度；"not only … but also""respectively"少用。
- **摘要单段**（`abstract-paragraphs`）：摘要是**一个段落**，六句逻辑（问题与动机、缺口、想法、证据、结果、影响）。顶会、
  Elsevier/IEEE、Nature 子刊一律单段；只有期刊明确要求 structured abstract 时才分段。
- **正向文体纪律**：每段单一论点，主题句是**论断**不是预告（"The mask design dominates the
  contribution" 而非 "We now discuss the mask design"）；具体动词优先于名词化堆叠；主动语态与 we
  优先；**定量声明必须带数字与出处**（"substantially better" → "reduces the mean gap by 2.1 pp
  (Table 4)"，数字用宏或原表）。
- **时态惯例**：方法与模型描述用现在时；实验执行与观察用过去时；结论性陈述用现在时——按目标 venue
  相邻论文校准并全文统一。
- **词汇纪律：领域相邻论文用什么词就用什么词**（`obscure-word`）。机器写作偏爱书面化的生僻词，SCI 论文用的是
  领域内的平实词。替换表（左 → 右；`stylecheck.py` 逐词报出，一成以上已发表论文用过的词放行）：
  elucidate → explain；delineate → describe；underpin → support；salient → main；myriad / plethora → many；
  intricate → complex；nuanced / holistic / multifaceted → 删掉或写出具体差异；synergistic → combined；
  harness / leverage / utilize → use；bolster → support；foster → encourage；garner → gain；pertinent →
  relevant；endeavor → effort；ameliorate → improve；expedite → speed up；necessitate → require；
  encompass → include；albeit → although；whilst → while；hitherto / heretofore → so far；vis-à-vis →
  compared with；in lieu of → instead of；paramount → most important；quintessential → typical；
  meticulously → carefully；pivotal / cornerstone → key / basis；landscape / realm → field；testament →
  evidence；underscore / showcase / unveil → show；unravel → explain；embark → begin；pave the way → enable；
  shed light on → explain；cutting-edge → recent；groundbreaking / transformative / tapestry / usher /
  intriguing / elegant / noteworthy / profound / sheer → 删；commence → begin；ascertain → determine；
  exemplify → show；posit → propose；purport → claim；substantiate → support；corroborate → confirm；
  amalgamate → combine；juxtapose → compare；hinges on → depends on；boils down to → reduces to；akin to →
  similar to；wherein → where；whereby → by which；thereof / therein / hereinafter → 改写；aforementioned →
  these；burgeoning → growing；ubiquitous → common；seminal → early；immense / vast → large。判据不是
  "词难不难"，而是目标刊物的论文用不用：拿不准就查语料，语料用的词即使在表里也保留。
- **语域下限：平实不等于口语**（`colloquial-word`、`so-clause`，词汇纪律的另一头）。把生僻词换成平实词以后，稿件容易滑到口语一侧，SCI 论文
  用的是书面形式。替换表（左 → 右；机检逐词报出，一成以上已发表论文用过的词放行）：
  a lot of / lots of / plenty of → many、much；a bit → slightly；a couple of → two、a few；kind of / sort of → 删
  或写出是哪一种；really → 删；big / huge → large；tired → fatigued；get / got → obtain、become；thing / stuff →
  写出所指；nowadays → currently；cheap → inexpensive、less costly；pick → select；figure out / find out →
  determine；come up with → devise；look at / look into → examine；make sure → ensure、verify；go up / go down →
  increase / decrease；end up → result in；more and more → increasingly；and so on → 列全或删；about / around
  加数字 → approximately；缩约形式（don't、it's、we've）一律写开；句首的 So / Plus 改 therefore / in addition。
  用 ", so" 连接的因果分句已发表论文几乎不用，改成 and therefore、hence，或拆成两句。领域里本来
  就这样叫的词不在表里：crew、shop、people 在调度与人因论文里是术语。中文同理：好多、一大堆、搞清、搞定、
  弄清、差不多、没法、说白了。**程序里的名字不是论文术语**：结果文件的列名、配置键、变量名（`paid_gap`、
  `no_direct`）先译成论文术语再进正文，对照表由写稿技能维护并机检。
- **符号与连字符纪律**（`symbol-for-word`、`table-arrow`、`hyphen-chain`、`compound`、`straight-quotes`）：
  - 正文散文与表头**不用箭头和运算符代替词语**：`A → B`、`$\to$`、`↑`/`↓`、`3×`、`+2.1%`、`≈`、`/` 表示
    "或"，都改成词（leads to、higher is better、three times faster、an increase of 2.1 points、about）。
    表格里"越低越好"写进表注，不在表头挂箭头；增减量给自己一列并带单位，不用 `(+)`/`(−)` 标记。
    豁免：均值±标准差的 `±`、数学环境内的全部运算符。
  - 连字符只用于领域惯用的复合词与消歧，**不叠两个以上**（feasibility-mask-guided、graph-attention-based-
    decoder 改写成短语或已定义的术语）；前缀词按领域拼法（nonlinear、subproblem、preprocessing、
    multiobjective 等不加连字符；已发表论文用过的连字符拼法照用；branch-and-bound 一类固定名称不算）；连字符复合词每千词 20 处上下，不超过 30。
  - **CamelCase 自造名只许一个**（方法总名，如 FeasiSched），其余机制一律小写普通名词；
    `stylecheck.py --method-name` 声明那一个。
  - **中文正文用全角标点**：引号写“ ”，不留 ASCII 直引号；汉字旁的逗号、分号、冒号用全角。
    `称为"对齐过滤",阈值取 0.1` 改成 `称为“对齐过滤”，阈值取 0.1`。机检报出包住汉字的直引号，
    汉字旁的半角 `, ; :` 给 note；英文词之间、数字之间的半角标点不受限。

## 2. 深层纪律：读者模型与具体性（质量的主体）

- **读者模型**：目标读者是熟悉全部基线的审稿人。背景只为定义记号服务，能引用就不解释——不讲
  PPO 是什么、transformer 是什么；该读者已知的句子一律删。
- **段落具体性**（`empty-paragraph`、`summary-sentence`）：方法与实验节**每段至少含一项具体物**——数字、公式引用、表图引用或具体例子；
  四者全无的段落是填充，删；无法删的留"待补事实"占位交作者。
- **因果解释**：结果段不止于"A 优于 B 2.1 pp"，必须有一句**机制解释**（"因为掩码进入 softmax 归一化项，
  梯度只在可行集内比较，所以…"）并指向背书它的消融或探针（Table 5）。
- **引用有评价**（`citation-cluster`）：一处引用 ≤4 篇；引用某工作就给它一句具体评价（做了什么、缺什么），不写
  "several works [3–9] have explored"。
- **事实清单先行**（写法本身）：每节动笔前先列纯事实条目——数字、公式号、引用、表图号、结论——再据此
  成文；**每句话都能回指某条事实，回指不到的句子即填充**。润色已有文本时，事实清单从文本自身反推。
- **反向大纲**：每段首句连读必须自己讲得通论证；讲不通的地方是段序或主题句的问题，不是措辞问题。

## 2.5 证明与推导的排版（`prose-proof`、`relation-chain`、`display-form`）

机器写作把证明写成一段散文，把等式链塞在句子里。数学领域的惯例是**分行连续推导**：

- 定理类环境之后用 `proof` 环境；推导用 `align` / `align*`，**每行一步**，步与步之间的依据写在行末
  `&& \text{(by Lemma 2)}`、`\text{(by the triangle inequality)}`，或引用式号；只给后文要引用的行编号
  （`align*` + `\tag` 或 `\notag`）；以 `\end{proof}` 收尾，不写"which completes the proof"。
- 正文里的推导同理：一个行内公式只放**一个关系式**（`$a = b$`），`$a = b = c = d$` 一律改成 `align`；
  一个证明超过约 120 词却没有任何 display 数学，就是段落式证明，重排。
- 文字只做三件事：说明要证什么、交代每步用了什么、指出结论；不复述公式已经写明的内容。

段落式 → 分行式（内容不变）：

```latex
% 段落式（机器写作）
We have $\nabla J = \mathbb{E}[\nabla \log \pi\, A] = \mathbb{E}[g]$ by the log-derivative trick, and since the
mask keeps the distribution valid on the feasible set the estimator is unbiased, which completes the proof.

% 分行式
\begin{proof}
By the log-derivative trick,
\begin{align*}
\nabla J &= \mathbb{E}[\nabla \log \pi(a \mid s)\, A(s,a)]      && \text{(policy gradient theorem)} \\
         &= \mathbb{E}[g]                                        && \text{(definition of $g$ in (7))}
\end{align*}
and $\pi$ remains a distribution on the feasible set under the mask, so $g$ is unbiased.
\end{proof}
```

### 带编号公式的两种排法

显示公式与前后文字的关系有两种写法，一篇稿件只用一种：

- **句内式**（数学类刊物与会议的惯例，机检默认）：公式是句子的一部分，按句子加标点，公式后可以用 where 接着写。
  上面的分行式证明就是这种写法。
- **引用式**（`stylecheck.py --display-style cited`；家族写稿技能生成的稿件用这一种，是用户定的稿件体例）：
  带编号的公式**末尾不加标点**；公式前是一个**完整的句子，句末写出该公式的编号**；公式后**另起新句**，不用
  where / with / and 接续。句中写 Eq.~(n)，句首写 Equation~(n)，多个写 Eqs.~(a) and~(b)，约束写
  Constraints~(a) to~(b)。定义模型组件的长行内式改成编号公式再引用。不带编号的 `align*`（证明里的中间步）
  不受这三条约束，行末的依据照旧。豁免：在 `\begin{equation}` 那一行加 `% style-exempt`。

句内式 → 引用式（内容不变）：

```latex
% 句内式
If worker $h$ starts the stage at time $t$, the stage lasts
\begin{equation}\label{eq:duration}
d = \big\lceil \bar{d}\,(1 + \kappa f_h(t)) \big\rceil,
\end{equation}
where $\kappa = 0.12$ and the duration is fixed when the stage starts.

% 引用式
When worker $h$ starts the stage at time $t$, the duration of the stage is given by Eq.~\eqref{eq:duration}.
\begin{equation}\label{eq:duration}
d = \big\lceil \bar{d}\,(1 + \kappa f_h(t)) \big\rceil
\end{equation}
The coefficient is $\kappa = 0.12$, and the duration remains fixed once the stage has started.
```

引用式下机检三件事（`display-form`，选了引用式就照拦）：编号公式的行末有 `,` `.` `;`；公式前的句子没有以句号结束或没有引用该公式的标签；
公式后的文字以小写词开头。"每个编号公式都在正文被引用"由写稿技能的 `check.py` 核对（`equations`）。

## 3. 反防御性写作（与 AI 痕迹并列的第二类文体病）

防御性写作 = 为预防审稿人挑刺而堆砌的对冲、免责、预先辩护与过度限定。每句单看都"稳妥"，合起来论断
发软、边界散落全文，审稿人读到的是作者自己没把握。顶刊的实际文风是**论断干净、边界集中声明**。五条纪律：

1. 每个结论句**至多一个限定词**，禁止双重对冲（"may potentially""可能在一定程度上"）。
2. 限定必须**可判定**——"on instances up to $n=100$"合规，"in some cases / 在某些情况下"不合规。
3. 禁止无信息句：元评论（"It should be noted that"）、假想反方（"One might argue"）、道歉与借口
   （"Due to space limitations"）删掉后论文没有任何损失。删引导语，留下句中的事实与指向。
4. **修复过度声称的唯一正确动作是收窄到证据边界并给出数字，禁止用软化词修复**。反过来，删掉一个没有
   证据支撑的对冲等于加强 claim，同样不能由润色代劳。两类句子本技能只标出并留待补事实占位，收窄与加强
   由作者决定。
5. 结论句写干净，适用边界、免责与后续工作统一进 limitations 节（引用研究边界表），不在每个结论后重复
   挂限定尾巴；"据我们所知"在摘要之外只用一次，挂在那一条优先权声明上。

### 3.1 九种形态、机检与改法

括号里是 `stylecheck.py` 的检查名，改动清单的"规则"列就写它。九种里只有对冲在已发表论文里常见（每千词 1–3 处），其余八种在半数以上的论文里
一处都没有，出现就先改。

| 形态 | 例（英 / 中） | 判定 | 改法 |
|---|---|---|---|
| 对冲过密（`hedge`） | may、might、possibly、perhaps、potentially、to some extent、relatively、arguably、somewhat、seems to、we believe；可能、或许、也许、大概、似乎、在一定程度上、我们相信 | 每千词超过 4 处（运筹 2.4，机器学习 4.8）列为先改 | 有证据的换成数字与出处；没有证据的保留并交作者 |
| 对冲堆叠（`stacked-hedge`） | may potentially、could possibly、we believe … may；可能在一定程度上 | 同一句两个就报 | 只留一个，优先留可判定的那个 |
| 不可判定的限定（`vague-qualifier`） | in some cases、in many settings、under certain conditions、under mild assumptions、to a large extent、in some sense；在某些情况下、在一定条件下、在适当条件下 | 同一句里没有数字、公式、引用、交叉引用、附录或例子就报；"in some cases where …"当场点名条件的不报 | 写出条件（规模、参数范围、表号、假设编号）；原文与附带材料都没有就留待补事实 |
| 元评论（`meta-comment`） | It should be noted that、We would like to stress、It is worth mentioning、Needless to say；需要指出的是、必须强调、值得一提的是、不言而喻 | 出现就报 | 删引导语，直接陈述 |
| 预先辩护（`defence`） | One might argue、It could be argued that、Admittedly、句首的 Of course、While it is true that；有人可能会认为、诚然、不可否认、固然、句首的"当然，" | 出现就报 | 删假想反方，证据句直接陈述；没有证据的真弱点交作者，由作者决定补证据还是写进局限节 |
| 局限节外的免责（`disclaimer`） | We do not claim、This does not mean that、is not intended to、We acknowledge that；本文并不声称、这并不意味着、并非要、我们承认 | 局限节外就报，节内 note | 整句迁入局限节，能写成可判定条件就写；无信息的删 |
| 局限节外的范围声明与后续工作（`scope-caveat`） | beyond the scope of this paper、We leave X to future work、Future work will；超出本文的研究范围、留待今后研究、未来工作将 | 局限节外就报，节内 note | 整句迁入局限节或结论末段 |
| 道歉与借口（`excuse`） | Due to space limitations、Unfortunately、Regrettably、We apologize；限于篇幅、由于时间所限、遗憾的是 | 出现就报 | 删借口，留指向（"证明见附录 B"）与事实 |
| 新颖性对冲重复（`novelty-hedge`） | to the best of our knowledge、as far as we know；据我们所知 | 摘要之外出现两次及以上就报（全稿合计） | 留挂着主要优先权声明的那一处；重复同一声明的删重复句，另一条声明交作者 |

**局限节怎么认**：标题含 Limitations / Discussion / Conclusion / Future work / Threats to validity / Outlook /
Scope，或含"局限、不足、结论、讨论、展望、未来、研究边界、适用范围"的节、小节与 `\paragraph{}` 引导段（引导段
到空行为止）；文件名含这些词时整个文件都算。没有任何节标题的片段（粘贴的一段话）只给 note，定稿时再放进局限节。
摘要按 `abstract` 环境、标题为 Abstract 或"摘要"的节、文件名认。

**合法限定**（不改；机检误报时在该行加 `% style-exempt`）：带数字的统计不确定性（置信区间、标准差、
"$p<0.01$"）；明确的适用条件（"on instances up to $n=100$""当 $\tau \ge 0.1$ 时"）；引用的他人原文与审稿意见；
问题定义里表示"允许"的 may（"each operation may be processed on any eligible machine"，能改成 can 就改，
含义不变），数学里的 "possibly non-convex" 同理。

**回复信与 cover letter**（`--genre rebuttal` / `--genre letter`）：致谢、"We would like to clarify"、让步与
道歉是体裁礼节，降为 note，每条回答至多各一处；范围与免责本来就是回复信要谈的内容，不查。对冲、堆叠与
不可判定的限定照查：回复信最需要可判定的答复。

## 3.5 脚手架（`enumeration`、`summary-paragraph`、`roadmap`、`parenthesis`、`abbreviation`、`list`）

机器写作用结构标签代替结构本身。以下都是脚手架，叙述顺序对了它们就多余：

- **枚举标签**：段内 "(i) … (ii) … (iii)"、"First, … Second, … Finally" 每节至多 1 组；贡献列表之外
  的 itemize / enumerate 不进正文节。
- **总结段与路线图段**："In summary / To summarize / Taken together / 综上 / 总之" 开头的段落只许在结论节；
  "The remainder of this section is organized as follows / 本节其余部分安排如下" 只许在引言（且仅当
  venue 惯例需要）。
- **句首提示词**："Note that / Importantly / Interestingly / Crucially / In particular / In other words /
  To this end" 算作句首连接词；删掉后语义不变的一律删。
- **括号插入**：散文括号每千词十几个（引用与年份不计），超过 28 个就太碎；"i.e. / e.g. / etc." 每千词一处上下，能点名就点名。

## 4. 机检、校准与豁免

- **机检**：`stylecheck.py`（读法见 `stylecheck.md`）。`FAIL` 只有用户定过的两条：破折号，以及选了引用式时的公式体例；`look` 是比十篇已发表论文里
  九篇都多的习惯，先改；`note` 供人判断。无脚本时的 grep 粗查：`grep -c ";" sections/*.tex`、`grep -cE -- "---|: [a-z]" sections/*.tex`、
  `grep -cin "moreover\|furthermore\|delve\|leverage" sections/*.tex`，噪声大，准数以脚本为准。
- **Markdown 与纯文本**：标题按节处理（方法、实验、问题节接受段落具体性检查，总结段与路线图段按所在节判定，
  "摘要"一节接受单段检查）；表格、引用块、代码、HTML 注释不计入正文，表内的箭头仍然报出；字面的 `%` 不再
  吞掉该行其后的内容。逐项处理见 `stylecheck.md`。
- **对照范围**：自带 `or`、`ml`、`general` 三份；要对照目标刊物，用 `style_baseline.py` 量它的已发表论文，**十篇以上**才量得出上限，两三篇只能当
  参考。有作者自己的旧稿时同法量一份，稿件向作者靠而不向通用学术腔靠。
- **豁免**：合法例外在该行加 `% style-exempt`（Markdown 里写 `<!-- style-exempt -->`）——数学与伪代码里的
  分号冒号、引用他人原文、术语首次定义的强调、Harvard 多引文列表的分号。Markdown 的 `>` 引用块整体视为引文，
  不必逐行加。

## 5. 体裁规则

- **论文正文、摘要、研究方案**：全部条款。
- **rebuttal 回复信**：礼节句式、编号冒号与加粗定位是体裁结构，不受标点与强调条款约束；命名与缩写
  纪律、禁用词、对冲、节奏同样适用；回复信沿用稿件已定义的机制名与缩写，不另起新名。机检加
  `--genre rebuttal`：礼节、让步与道歉句降为 note，范围与免责声明不查（§3.1）。
- **cover letter**：首末段礼节句豁免标点与加粗条款；期刊名用斜体宏（不计入 `\emph` 预算）；其余与正文
  同标准——句长有长有短、无 novel/significantly、无句中冒号与破折号。机检加 `--genre letter`，同上。
- **中文文本**：标点与词表自动切换——正文不用"——"与句中"："，引号与汉字旁的逗号、分号、冒号用全角，
  连接词与对冲按中文词表，不造"××感知/××驱动/××增强"式新词；段首引导词用 `\paragraph{}` 而非 `\textbf{状态。}`。空话与生僻词
  （赋能、抓手、底层逻辑、闭环、颗粒度、擘画、彰显、凸显、阐释、诠释、赋予、不可或缺、举足轻重、行之有效、
  深度融合、全方位、多维度、层层递进、应运而生）改成具体动作或删；"（一）（二）"枚举每节至多 1 组，"综上"
  段只在结论；证明同样分行推导。

## 6. 诚实边界

文体规则显著降低但不能消除 AI 痕迹——终稿建议作者人工通读定稿；AI 辅助的披露按目标 venue 政策如实
处理。目标是写出资深学者水准的文章，不是规避检测。
