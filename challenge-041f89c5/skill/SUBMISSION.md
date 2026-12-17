# 科研选题与创新性评估 Skill · 提交说明

## 好任务

科研人员在立项、投稿和项目申报之前，必须回答四个连在一起的问题：这个设想能不能写成可检验的问题、别人已经做到哪一步、自己的增量在哪里、以现有数据和条件能不能做成。基础 Agent 在这条链路上反复出现四类可检查的失误：把“检索不到”说成“尚无人研究”，把旧方法换一个应用场景说成理论创新，把可行性写成一句“技术路线可行”，以及只报告支持性证据而把相反结果留在正文之外。本题的 3 个固定案例正是围绕这四类判断组织多来源材料，要求评估结论能回到具体来源位置，并区分材料事实、合理推断、假设与无法确定项。

## 好作品

提交的是 `evidence-led-research-topic-assessment` Skill（`SKILL.md`）+ 结构 schema + 依赖零安装的校验/预览脚本 + 失败处理矩阵 + 离线自检 harness。

- **输入**：`/input/case.json`、任务说明与实际提供的论文/记录/附件（PDF 读实际文件，不依赖文件名或领域标签补造数据）。运行预算为 64 次模型请求 / 900 秒 / 16384 tokens 每响应。
- **处理**：先读输入并立刻写出结构完整的 `result.json` 骨架（`status: partial`），再按“证据矩阵与纳排 → 可证伪问题 → 创新点逐条边界 → 可行性前提审计 → 综合与冲突证据 → 校验/预览”的顺序增量落盘。四条强制协议：① 研究问题拆成对象/数据/方法/对照/结局/时间窗/证伪条件；② 创新点逐条给出 `claim_type`、四维 `comparison`、`nearest_sources`、`verdict` 与置信度，**检索缺失不等于新颖**；③ 可行性逐前提给出类别、状态、核验动作、失败后果与 `decision_link`，纯假设不能标 `supported`；④ 冲突、阴性结果、更正/撤稿、样本重叠与无法访问材料独立成行，不折叠进正文。
- **输出**：`/app/output/result.json`，保留案例原始 `output_contract` 的全部字段（同名顶层字段，并在 `output_contract_keys` 记录），包含 `case_id`、`status`、`research_question`、`search_protocol`、`evidence_matrix`、`comparison_groups`、`comparability_limits`、`innovation_claims`、`feasibility_audit`、`synthesis`、`sources`、`change_record`；可选 PNG/PDF 预览由 `result.json` 派生（无 Pillow 时降级为 Markdown）。
- **校验与异常**：`scripts/validate_result.py` 检查结构、两条强制子协议、跨引用（`nearest_sources`/冲突来源/证据编号）、重复 `source_id` 与契约字段；`references/failure-handling.md` 覆盖空检索、文献过少、冲突证据、来源不可访问、契约缺失、编号冲突与预算耗尽；空证据只在 `status: partial|failed` 且记录限制时允许通过，避免为了过校验而编造行。
- **自检**：`scripts/benchmark.py` 用三组合成诊断案例（检索缺失当新颖、假设当可行性、缺冲突与回链）对比未约束输出与契约输出的可机器复核指标。

## 好效果

本 Skill 把四个判断侧面变成可复核的硬约束：每条创新判定必须绑定真实存在的最近来源，每条可行性前提必须带核验动作和失败后果，相反证据必须独立登记，任何结论都要能回到 `source_id@locator`。与没有这些约束的通用提示相比，它减少了“检索不到=新颖”“技术路线可行=可行”“只列支持证据”的返工，并把判断条件随结论一起输出，便于独立复核。

`scripts/benchmark.py` 的合成诊断把上述差异量化为逐指标 base→skill 差值（结构通过、来源回链率、新颖性边界、可行性完整性、冲突登记），任何人可用同一脚本复算；这些数字是方法自检诊断，不是官方分数。实际效果以平台在 3 个固定案例上的对照评测为准，本说明不声称任何未经验证的官方增益。

（本说明及提交文件不含账号凭证或 API Key。）
