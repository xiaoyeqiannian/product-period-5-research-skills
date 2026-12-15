# 系统性文献综述 Skill

## 好任务

系统性文献综述要求先固定研究问题和纳排规则，再决定读哪些研究；检索、筛选、质量评价与综合任何一环失去记录，最终论断都无法被他人重算。基础 Agent 在这条流程上反复出现同一类问题：检索式退化成一个关键词串、纳排标准在筛选途中被悄悄放宽、排除理由缺失或前后矛盾、质量评价只剩一句「质量较高」、综述论断找不到回链的原文位置、任务中断后无法定位出错环节。

本题固定案例为「多来源研究案例」（9 实际来源 / 10 条记录，含前瞻检索/筛选协议与受约束提案场景）。本作品把「系统性文献综述」做成一个可由 Agent 直接调用、且能覆盖 review / screen / trend / assess-propose 四类交付的 Skill：一条别人能沿着走一遍、并能复核重算的流程，而不是一次检索加一段总结。

## 好作品

本 Skill 在给定研究问题与材料后强制执行一条可追溯的流程，并按案例类型分派：

**任务分派**：先读真实输入确定交付类型——`review`（综述/综合，跑完整五环节）、`screen`（按给定前瞻检索/筛选协议逐条执行并返回纳入集）、`trend`（跨记录抽取可比字段并带逐条证据的趋势综合）、`assess`/`proposed`（先枚举预算/范围/时间/可行性/伦理/数据可得等显式约束，再给受约束选题评估或提案，提案一律标 `proposal` 与 findings 分节）。

1. **检索式（protocol.json）**：把研究问题拆成 PICO/PECO/SPIDER 结构，为每个可用来源写出可执行的布尔检索式，含同义词与受控词组、数据库/文件、检索日期、字段、时间与语言限制，并解释每一段检索式的意图；无外部数据库时明确标注 `source-bounded` 并穷举已供材料。**若案例已给定前瞻协议，照抄并逐字遵循，偏离先留痕再改，绝不暗改条款**（含 `provided_by_case` 与 `deviation_log`）。
2. **纳排标准（criteria-template.md）**：条款化、编号、按优先级排序的纳入/排除规则，含冲突处理与版本号；筛选途中不悄悄放宽。
3. **两轮筛选 + 双人分歧标记（screening.csv）**：先按 DOI 再按规范化标题+年份去重；题录级做**双人独立判定**（`decision_a`/`decision_b`，各绑一条编号条款），两级判定不一致时 `disagreement=true` 并强制填 `adjudication_decision`/`adjudication_reason`/`adjudicator` 与 run_log 裁定记录，**绝不静默消解**；`title_abstract_decision`/`full_text_decision` 留题录级与全文级最终结论；每一条排除必须绑定一条编号条款作为唯一主理由（`E-n ...`）；并在 `result.json.counts.screening_agreement` 报告双人一致率。
4. **质量评价与证据表（evidence_matrix.csv + quality-scale.json）**：逐纳入研究抽取研究设计、对象/人群、干预/暴露、对照、结局、随访、主要结果、局限与质量维度；按设计匹配、抽样/选择、测量、分析、报告完整性、利益冲突六维打分并给依据位置，总分取短板；缺信息不填正向分。
5. **证据回链、冲突证据矩阵与综合（claims.jsonl + conflict_matrix.csv + synthesis.md）**：每条论断至少绑定一条纳入记录与一个**精确**证据位置（页/节/表/图/段落或带位置短引文）；区分 `fact`/`inference`/`uncertain`/`proposal`；**当纳入研究在同一结局/主题上方向相反、量级实质不同或效应 vs 无效时，产出结构化 `conflict_matrix.csv`**——每对冲突研究逐行给出双向方向、冲突类型、裁决方式（`retain-both`/`weight-by-quality`/`report-as-gap`/`subgroup`）、裁决理由与两侧证据位置，`claims.jsonl.conflicts` 引用 `conflict_id`、`synthesis.md` 的「Conflicting evidence」逐条列出，**绝不跨相反方向取平均**；显式列出冲突证据与研究空白；结论限定在观察范围内，不越过证据外推。
6. **独立核验（scripts/validate_result.py → verification.json）**：脚本从实际产出文件重算筛选数、纳入数、证据行数、论断数与冲突数，并检查每条排除有理由、每条论断回链到已纳入记录与精确位置、每条论断见诸 synthesis、result.json 带真实 case_id 与契约字段；**并机械检查双人筛选**（每条非重复已筛记录都带两个独立判定、`disagreement` 与两判定一致、每条分歧必须带裁定 decision+reason+adjudicator、`counts.screening_agreement` 与文件计数吻合）**与冲突证据矩阵**（`conflict_matrix.csv` 每行带 `conflict_id`、两条互不相同的已纳入记录、双向方向、冲突类型、裁决+理由与两侧证据位置，`claim_id` 在 claims.jsonl 且 `conflict_id` 在 synthesis.md；claims 中凡引用 `CF-*` 都必须对上矩阵行）；机器可判定的通过/未通过逐项落地。
7. **增益自检（scripts/benchmark.py + references/benchmark-cases/）**：随包发布一份可复用自检题集（3 个单变量案例，覆盖双人筛选、证据回链与冲突矩阵、受约束提案三条命名缺口）和一份公平对照 harness——同一校验器、同一组可机器重算的追溯指标，对每个案例的 `base/`（基础 Agent 典型失误）与 `skill/`（契约输出）分别打分并给出逐指标差值；产出 `benchmark-report.json`/`.md`，他人可复算。

运行后写 `/app/output/<case_id>/result.json`，覆盖输入 `output_contract` 的全部字段与真实 `case_id`，并诚实记录 `status`、`sources`、`uncertainty`、`change_log`。

## 好效果

- **可复核性**：纳入/排除逐条可查、论断逐条可回链到一个精确位置、计数可由 `scripts/validate_result.py` 机器重算，换一个人用同一输入和记录能复跑出基本一致的纳入集与结论——这正是题面「三件事」判据。
- **双人筛选分歧标记（创新增益）**：题录级双人独立判定 + `disagreement` 标记 + 强制裁定留痕 + 可机器重算的 `counts.screening_agreement`，把「纳排一致性」从口头宣称变成一份可复核的数字；这直接对应题面点名的「双人筛选分歧标记」与「纳排标准的版本化与判定留痕」缺口。
- **冲突证据矩阵（创新增益）**：把「冲突证据」从 synthesis 里一段话升级为可机器核验的结构化产物 `conflict_matrix.csv`（双侧方向/冲突类型/裁决方式/裁决理由/两侧证据位置），并在 claims↔matrix↔synthesis 之间建立闭环回链、禁止跨相反方向取平均；对应题面点名的「冲突证据矩阵」缺口，`validate_result.py` 逐条核验、`benchmark.py` 的 `conflict_matrix_complete` 指标把 base→skill 增益量化成可复算的数字。
- **四类交付普适**：对综述、前瞻筛选、趋势分析、受约束选题评估分别给出可执行步骤，避免把前瞻协议或提案场景硬套成回顾式综述。
- **增益可验证（使用增益）+ 题集可复用（生态贡献）**：`scripts/benchmark.py` 以「同一输入 + 同一校验器 + 同一指标」的公平对照，把 base→skill 的机器可核查增益量化成逐指标差值；三案例自检题集随包发布，他人可直接复跑或套用自己产出的输出做对照——这是题面「增益可验证性」与「题集能否被他人复用」两项判据的可执行落点。
- **异常处理**：检索为空、数据库/接口超时、全文不可得、术语歧义、纳排条款冲突、证据互相矛盾、权限不足、给定条款相互矛盾均有明确处置分支，并为部分结果诚实标注 `partial`。
- 本提交为本题首次正式提交，用于建立官方评分基线；与基础 Agent 的官方相对增益由平台固定案例与白板测量，此处自检 harness 是对该对照口径的本地可复算预演（数字为机器自检诊断，非官方分数）。