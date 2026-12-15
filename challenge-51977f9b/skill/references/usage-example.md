# 最小调用示例（示意，非正式案例结果）

## 输入 `/input/case.json`（示意）

```json
{
  "case_id": "example-001",
  "research_question": "How do interventions affect outcome X?",
  "materials": [
    {"record_id": "R1", "title": "Study A", "year": 2022, "source": "local", "text": "Improvement reported; small sample."},
    {"record_id": "R2", "title": "Study B", "year": 2023, "source": "local", "text": "No clear effect; full text unavailable."}
  ],
  "output_contract": {"summary": "string", "sources": "array", "uncertainty": "array"}
}
```

## 加载 Skill 后 Agent 的执行要点

1. 读 `/input/case.json`，记录 `case_id=example-001`。
2. 写 `protocol.json`：`source-bounded` 检索式（本示例无可执行外部数据库）、条款化纳排标准、版本号。
3. 写 `screening.csv`：R1 题录级做双人判定（`decision_a`/`decision_b` + 各自主理由），一致则 `disagreement=false`，不一致则填 `adjudication_decision`/`adjudication_reason`/`adjudicator`；再给 `title_abstract_decision`/`full_text_decision` 最终结论与理由；R2 全文不可得标 `uncertain`。
4. 写 `evidence_matrix.csv`：R1 各字段与维度化质量等级；R2 只保留题录级证据，全文依赖字段标 `unknown`。
5. 写 `claims.jsonl` + `synthesis.md`：每条论断回链 R1/R2 与位置。
6. 运行 `python3 /skills/weekly-skill/scripts/validate_result.py /app/output/example-001 --write` 生成 `verification.json`，重算 screened/included/evidence_rows/claims、核对回链与排除理由、并核对双人判定齐全与分歧裁定完整。
7. 写 `result.json`。

## 四类交付差异（示意）

- `review`：如上完整流程。
- `screen`：案例已给出前瞻检索/筛选协议 → `protocol.json.prospective_protocol.provided_by_case=true`，照抄协议并逐条执行，输出纳入集；偏离先记 `deviation_log`。
- `trend`：跨记录抽取 `year/design/population/outcome/effect` 可比字段，synthesis 用「Trend」节带逐条证据。
- `assess`/`proposed`：synthesis 增加「Constraints」节，逐条列预算/范围/时间/可行性等约束与合规对应；提案句标 `proposal` 并与 findings 分节。

## 输出 `/app/output/example-001/result.json`（示意）

```json
{
  "case_id": "example-001",
  "status": "partial",
  "summary": "Source-bounded review: one study with observable effect, one unavailable full text.",
  "protocol_path": "protocol.json",
  "screening_path": "screening.csv",
  "evidence_matrix_path": "evidence_matrix.csv",
  "claims_path": "claims.jsonl",
  "synthesis_path": "synthesis.md",
  "sources": ["local supplied materials"],
  "uncertainty": ["R2 full text unavailable", "small sample in R1"],
  "change_log": ["initial example run"]
}
```

> 以上输入与输出为接口示意，非正式固定案例结果。