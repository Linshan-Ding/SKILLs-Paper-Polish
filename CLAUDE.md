# SKILLs-Paper-Polish

领域无关的学术文本润色与去 AI 味技能 `paper-polish`。技能就是根目录的 `paper-polish/`（不在 `.claude/skills/` 下）：在本仓库开的会话里直接
Read 它的 SKILL.md；装到别的项目是整目录拷贝。单独使用不依赖其它技能。

本仓库是**公开**的，也是 `SKILLs-OP-Paper` 与 `SKILLs-ML-Paper`（私有）两组技能的文体层正本：两组各带一份副本，用它们的 `shared.lock.json` 按
提交锁定（OP 从这里同步，ML 从 OP 同步）。只把文体规则与脚本放在这里；两组私有仓库的脚本、模板与约定清单不搬进来。

## 维护纪律

- 检查按名字叫，名字是三个仓库共用的接口（`stylecheck.py --list`）；改名要同步两组的文档。
- 每条规则配正例与机检。新增检查：`CHECKS` 加一行，`tests/fixtures/` 埋一处，`tests/run_fixtures.py` 的期望表加一行，再重量三份范围
  （`style_baseline.py`；语料是公开论文的 LaTeX 源码，不入库）。
- 尺度来自已发表论文的分布，只提示不拦。拦的只有用户定过的：正文不用破折号，以及选了引用式时的公式体例。这一条不要弱化。
- 改动后跑 `python tests/run_fixtures.py`，全部通过才提交。
- 改动在 `claude/*` 分支上提交并推送，验证通过后由助手自己建 PR 并合并进 `main`，不留给用户手动拉取合并（用户定的约定）；随后在两组里同步副本。
