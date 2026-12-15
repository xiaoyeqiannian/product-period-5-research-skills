# systematic-literature-review — Skill 使用与方法说明

## 用途与适用条件

当任务要求做系统性/循证文献综述、证据综合、按前瞻协议的筛选、趋势分析或选题评估（含受约束提案）时调用本 Skill。适用于给定材料（本地文件、已供题录或全文、可访问数据库）的源约束综述；不负责单篇精读翻译、写作润色，也不替代事实与方法核验。

## 调用方式

本 Skill 由运行 Agent 作为指令加载。运行时契约：

- 输入：`/input/case.json`（含 `case_id`、任务目标、`materials`、`output_contract`，可能含已给定的前瞻检索/筛选协议或提案约束）与任务说明，以及材料/工件文件。
- 工作目录：`/app/work/<case_id>/`。
- 输出：`/app/output/<case_id>/`，含 `result.json`（覆盖 `output_contract` 全部字段 + `case_id`）及 `protocol.json`、`screening.csv`、`evidence_matrix.csv`、`claims.jsonl`、`synthesis.md`、`conflict_matrix.csv`（有冲突证据时）、`verification.json`、`run_log.jsonl`。
- 任务分派：`review`（综述/综合）、`screen`（按给定前瞻协议筛选）、`trend`（趋势分析）、`assess`/`proposed`（选题评估/受约束提案）四类，See SKILL.md「Task dispatch」。
- 资源：SKILL.md + `references/` 内模板与示例（检索式模板、纳排标准模板、质量量表、筛选表模板、证据表模板、输出 schema、最小调用示例、自检题集 `benchmark-cases/`）+ `scripts/validate_result.py`（机械复核）+ `scripts/benchmark.py`（增益自检 harness）。

## 关键方法

1. 先读真实输入与所有材料文件，禁止依据文件名/领域标签臆测内容；确定交付类型（review/screen/trend/assess-propose）。
2. 若案例已给定前瞻检索/筛选协议：照抄入 `protocol.json` 并标记 `provided_by_case=true`，逐字遵循；确需偏离时先在 `deviation_log`/`run_log` 记录理由与版本，绝不暗改条款。
3. 检索式可执行化：拆结构 + 布尔式 + 同义词/受控词组 + 数据库/字段/日期/语言限制 + 每段意图（用 `references/protocol-template.json`）。
4. 条款化纳排 + **双人独立题录筛选**（`decision_a`/`decision_b` 各绑编号条款）+ 分歧标记与裁定（`disagreement` + `adjudication_*`，不静默消解）+ 唯一主排除理由（`E-n ...`）（用 `references/criteria-template.md` + `screening-template.csv`）。
5. 逐维度质量评价 + 依据位置 + 短板等级如何影响结论（用 `references/quality-scale.json`）。
6. 论断逐条回链（claim_id → record_ids → 精确证据位置），区分事实/推断/不确定/提议；提案型结论一律标 `proposal`，与 findings 分节。**冲突证据矩阵**：当纳入研究在同一结局/主题上方向相反、量级实质不同或效应 vs 无效时，用 `references/conflict-matrix-template.csv` 产出 `conflict_matrix.csv`——每对冲突研究逐行给出双向方向、冲突类型、裁决方式与理由、两侧证据位置；claims 的 `conflicts` 引用 `conflict_id`、synthesis 的「Conflicting evidence」逐条列出；绝不跨相反方向取平均。
7. 独立核验：`python3 /skills/weekly-skill/scripts/validate_result.py /app/output/<case_id> --write` 重算计数并检查回链/排除理由/字段，以及**每条非重复已筛记录都带双人判定**、`disagreement` 与两判定一致、每条分歧都带裁定（decision+reason+adjudicator）与 `counts.screening_agreement` 是否同文件吻合；**冲突矩阵**核验 `conflict_matrix.csv` 每行结构（`conflict_id`、两条互不相同的已纳入记录、双向方向、冲突类型、裁决+理由、两侧证据位置）并校验 claims↔matrix↔synthesis 闭环回链，不靠叙述。
8. 增益自检：`python3 /skills/weekly-skill/scripts/benchmark.py /skills/weekly-skill/references/benchmark-cases --out-dir <dir>` 用同一校验器与同一组追溯指标，对每个自检案例的 `base/`（基础 Agent 典型失误）与 `skill/`（契约输出）做公平对照，产出 `benchmark-report.json`/`.md`；数字是机器自检诊断，不是官方分数。

## 适用范围与限制

- 结论以实际检查到的语料为界；来源受限时标注 `source-bounded`，不妄称全面检索。
- 不发明来源、不伪造软件状态或科学数据；缺信息记 `unknown`，缺依据的质量维度不允许记正向分。
- 受约束提案（预算/范围/时间/可行性/伦理/数据可得）逐一列出并给出合规对应，提案不作已观察结论。
- 服务失败、超时、全文不可得等产生 `status: partial` 的诚实部分结果。

## 失败处理与自查

- 失败分支见 SKILL.md「Failure handling」：空检索、超时、缺全文、术语歧义、矛盾证据、条款冲突分列处置。
- 自查：`verification.json` 的 `checks` 逐项反映机器可判定的通过/未通过；`run_log.jsonl` 保留时间戳、输入路径、动作、状态与错误文本。
- 增益自检题集：`references/benchmark-cases/`（3 个单变量自检案例 + `README.md`）可供他人直接复用，配合 `scripts/benchmark.py` 复算 base→skill 的逐指标增益；题集为合成示例，非官方固定案例。

## 依赖与配置

运行执行依赖 Python 3（仅校验脚本）；`references/output-schema.json` 是校验辅助模板，非对案例实际契约的替代。所有模板为可复用骨架，占位符必须按案例替换，不得作为案例结果提交。