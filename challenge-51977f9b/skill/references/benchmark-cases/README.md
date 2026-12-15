# benchmark-cases — 可复用的自检题集（synthetic，非官方固定案例）

这是一组随 Skill 一起发布、可供他人直接复用的**自检题集**：三个自包含的小型多来源研究案例，
每个案例含一个 `case.json`（研究问题/材料/交付契约/前瞻协议或提案约束）以及一对输出目录
`base/` 与 `skill/`。`base/` 复现题面所述「基础 Agent」在单一命名维度上的典型失误，
`skill/` 是符合本 Skill 契约的对照输出；两者**只差该维度**（单变量），因此用
`scripts/benchmark.py` 跑出的增益可归因。

| 案例 | dispatch | 单变量缺口 | 对应评分维度 |
|-|-|-|-|
| case-01-screen-dualreview | screen | 只有最终判定、无 `decision_a/decision_b`、分歧未标记未裁定 | 创新·双人筛选分歧标记 / 使用·纳排一致性 |
| case-02-review-backlink | review | 论断去掉 `record_ids`/`evidence_locations`；冲突只写进 prose、无结构化 `conflict_matrix.csv`（方向/冲突类型/裁决/依据位置） | 创新·证据表自动回链·冲突证据矩阵 / 使用·证据回链质量 |
| case-03-assess-bounded | assess | 提案混入 Findings、无 Constraints 段、无独立 Proposal 段 | 实际·结果可核验 / 可靠·易用（受约束提案分派） |

## 如何复用（他人 / 复审可直接照做）

1. 把某个案例的 `case.json` 当作 `/input/case.json`，按 `SKILL.md` 跑一遍五个环节，
   产出你自己的 `screening.csv / evidence_matrix.csv / claims.jsonl / synthesis.md / result.json`。
2. 把输出目录与 `base/`、`skill/` 一起交给增益自检：
   ```
   python3 scripts/benchmark.py references/benchmark-cases --out-dir <你的报告目录>
   ```
   `benchmark.py` 用**同一个校验器**（`scripts/validate_result.py`）和**同一组可机器重算的
   追溯指标**（纳排理由覆盖、论断回链覆盖、论断在 synthesis 中的引用、证据利用率、双人判定齐备、
   分歧裁定率、冲突证据矩阵完整性、synthesis 八个必备分节覆盖、约束枚举、提案独立分节），对 `base/` 与 `skill/`
   各自打分并给出逐指标差值（`skill − base`），输出 `benchmark-report.json` 与 `benchmark-report.md`。
3. 你也可以用同一 harness 套你自己的「基础 Agent 输出 vs 加载 Skill 输出」做公平对照：
   同一 `case.json`、同一校验器、同一指标函数，仅替换输出目录。

## 正当性与边界

- 本目录是**合成自检题集与示例输出**，不是官方三个固定案例、不是真实论文、不是预写答案；
  其中每个 `case.json` 与 `base/`/`skill/` 都是可读文本，`skill/` 是契约化的示例输出。
- `benchmark.py` 生成的数字是**机器可核查的自检诊断**，不是官方分数，也不是正式测评输出。
- 为遵守「提交包 ≤ 50 个 UTF-8 文本文件」的运行时上限，这些示例输出目录有意**省略了
  `run_log.jsonl`**（实测一次真实运行会按 `SKILL.md` 额外生成它）；`benchmark.py` 的指标也不读
  `run_log.jsonl`，因此不影响对照口径。
- 任何第三方可自由复用这套题集与 harness 复算本报告，这正是「题集可复用」的判定依据。