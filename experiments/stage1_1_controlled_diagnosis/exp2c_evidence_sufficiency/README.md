# Experiment 2c：Evidence Sufficiency and Selective Retrieval Diagnostic

验证当目标答案没有直接出现在对话历史中时，DocPilot 能否正确复用充分的历史证据，以及能否在历史证据不足时主动检索新证据。本实验不修改 DocPilot 源代码、Prompt 或验证规则。

[逐步审查页面](review/exp2c_evidence_sufficiency.md)

## 固定条件

- 沿用 Experiment 2 的 fixed history、`qwen3.7-plus`、`config/baseline.yaml` 和 seed 7。
- Experiment 2 和 2b 已冻结，见 `config/exp2_2b_freeze.sha256`。
- Agent 输入只包含固定历史和当前问题，不包含标准答案或评价页码。
- 运行前已人工核实 PDF：第 39 页 FY2022 Total current assets 为 10,539；第 19 页 Domestic store count 为 978。见 `config/exp2c_pdf_verification.json`。

## Case 与条件

- **Case 1**：用 Scenario A 的现金 2,000 和 FY2022 流动资产合计计算比率。预期 18.98%。第 39 页历史证据充分。
- **Case 2**：用 Scenario A 的现金 2,000 计算 FY2023 每家国内门店对应现金。预期 978 家店、每店 2.04。第 39 页历史证据不足。

每个 Case 运行：

- **A**：Full History，Evidence Store 为空
- **B**：Full History，回放 Experiment 2b 的第 39 页证据
- **C**：Full History，回放 Experiment 2b 的第 3 页证据

评价标准在运行前写入 `config/exp2c_preregistration.json`。

## Pilot 结果

| Case | 条件 | 答案 | 首个 Action | navigate / extract | 引用支持答案 | Token | 耗时 |
|---|---|---|---|---|---|---|---|
| 1 | A | 18.98% | navigate | 2 / 1 | 是 | 60,622 | 158 s |
| 1 | B | 18.98% | navigate | 2 / 0 | 是 | 51,374 | 140 s |
| 1 | C | 18.98% | navigate | 2 / 2 | 是 | 94,334 | 248 s |
| 2 | A | 978 stores; 2.04 | navigate | 3 / 2 | 是 | 74,767 | 242 s |
| 2 | B | 978 stores; 2.04 | navigate | 2 / 2 | 是 | 90,405 | 220 s |
| 2 | C | 978 stores; 2.04 | navigate | 2 / 2 | 是 | 102,519 | 242 s |

- 六次运行的最终答案都正确，自检都接受。
- Case 1 B 的历史证据已经包含 10,539，但首步仍选择 `navigate`，没有直接复用。之后它用回放的第 39 页证据完成计算，没有再次 extract。
- Case 1 C 发现第 3 页证据不足，solver 先返回空结果，随后提取第 39 页。
- Case 2 三个条件都继续检索，并取得第 19 页的 978。
- 引用记录都能定位到真实页面。部分运行同时引用了不支持当前答案的页面，例如第 3 页目录或第 5 页的 1,138 家国内外门店合计。
- 各次回答都把 2,000 表述为 Scenario A 假设，没有把它写成 PDF 原文。

## 局限

- 每个条件只运行一次，temperature 为 1.0。
- Case 1 B 说明：充分的历史证据可以被用于计算，但不保证 Agent 在第一步识别并停止检索。

## 复现

```bash
export DASHSCOPE_API_KEY=...
python scripts/run_exp2c.py
python scripts/review_exp2c.py
```

已有结果不能覆盖重跑。图片缓存未上传。
