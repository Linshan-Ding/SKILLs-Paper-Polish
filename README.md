# SKILLs-Paper-Polish

一个领域无关的 Claude Code 技能：对**已经写好**的学术文本做润色、去 AI 味与文体体检。输入一段或一篇稿子，输出意思一字不改、读起来像
资深学者手笔的版本，外加能逐条核对的改动记录。论文、学位论文、研究方案、基金本子、回复信、投稿信都行；中英文；`.tex`、Markdown、纯文本或直接粘贴。

## 用

把 `paper-polish/` 整个目录拷到项目的 `.claude/skills/` 或 `~/.claude/skills/`，然后直接说：

| 你说 | 它做 |
|---|---|
| 这篇稿子有没有机器写作的痕迹？先别改 | **体检**：只出报告 |
| 帮我润色这一节，去掉 AI 味 | **润色**：句级改写，附 diff 与改动清单 |
| 审稿人说方法节读不出贡献，太空了，重写 | **深度去 AI 味**：补具体物、删填充，空洞处留“待补事实” |
| 对冲太多，免责声明到处都是，读起来没底气 | **去防御性写作**：删引导语、收边界，要加强或收窄的句子交给你 |

四条不变量：不改事实、数字、引用与论断强度；不新增内容；每处改动可指到规则；交付可核对。

机检可以单独用：

```
python paper-polish/scripts/stylecheck.py sections/*.tex
```

它把稿子的文体习惯（分号、冒号、连接词、对冲……）同 49 篇已发表论文比，超过十篇里九篇的才提示先改；只有正文里的破折号会拦。对照目标刊物自己的
论文用 `style_baseline.py`。读法见 `paper-polish/references/stylecheck.md`。

## 仓库

```
paper-polish/SKILL.md       怎么用、不变量、步骤
paper-polish/references/    规则全文、改写正例库、机检读法、交付格式
paper-polish/scripts/       stylecheck.py、style_baseline.py、baselines/（三份已发表论文的范围）
tests/                      自测：python tests/run_fixtures.py
```

`SKILLs-OP-Paper`（运筹优化）与 `SKILLs-ML-Paper`（机器学习）两组论文技能各自带一份这里的规则与脚本，按版本锁同步；改文体规则只改本仓库。

文体规则显著降低但不能消除 AI 痕迹，终稿仍建议作者通读；AI 辅助的披露按目标刊物政策如实写。
