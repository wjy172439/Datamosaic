# Stage 1.1：Controlled Failure Diagnosis

通过控制变量实验，验证 Stage 1 中观察到的跨轮知识丢失、证据复用受限和已纠正知识重复丢失。本阶段不引入 Memory Module。

## 进度

| 实验 | 状态 |
|---|---|
| Experiment 2：Evidence Bottleneck | 已完成第 1 次试验，等待确认设计 |
| Experiment 1：Semantic Knowledge Loss | 未开始 |
| Experiment 3：Verified Knowledge Reuse | 未开始 |

[Experiment 2 审查页面](review/exp2_evidence_bottleneck.md)

## 固定条件

- DocPilot 源代码保持 `b8eb724`，未修改。
- 模型 `qwen3.7-plus`，Baseline 参数见 `config/baseline.yaml`，API key 从环境变量 `DASHSCOPE_API_KEY` 读取。
- 预处理文档与 Stage 0、Stage 1 相同。
- Stage 0 和 Stage 1 的结果已冻结，见 [`../FROZEN.md`](../FROZEN.md)。

## Experiment 2 设计

三个条件使用同一段固定历史（Case 04 的前三轮），历史答案已对照第 39 页资产负债表核实。为了能评价精度，第 1 轮加入了“所有比率以百分比表示并保留两位小数”的要求。目标问题是 `What was the ratio under Scenario A?`，预期答案 22.72%。

- **Native DocPilot**：原版 `conversation_to_question`，只含历史用户消息。
- **Full History DocPilot**：全部历史用户消息和助手答案。
- **Direct LLM Diagnostic**：与 Full History 完全相同的输入，直接调用一次模型，不经过 Agent，也不提供文档。

评价标准在运行前写入 `config/exp2_evidence_bottleneck.json`，校验值见 `config/exp2_preregistration.sha256`。

## 第 1 次试验结果

| 条件 | 答案 | 首步识别答案 | 步数 | 模型调用 | Token | 耗时 |
|---|---|---|---|---|---|---|
| Native DocPilot | 22.72% | 否 | 16 | 29 | 168,556 | 450 s |
| Full History DocPilot | 22.72% | 是 | 6 | 10 | 50,068 | 136 s |
| Direct LLM Diagnostic | 22.72% | — | 0 | 1 | 527 | 6 s |

- 两个 DocPilot 条件开始时 Evidence Store 都为空，唯一可用动作是 `navigate`。`answer` 都在第 4 步、提取到证据之后才可用。
- **Full History**：模型在第一次决策时就认出历史中的 22.72%，并明确表示不需要检索，但只能选择 `navigate`。随后它浏览 20 页、提取第 39 和 44 页，没有重新计算，直接沿用历史答案。最终证据是第 39 页的资产负债表，与问题相关。
- **Native**：输入中没有历史答案，Agent 重新查找并计算。它浏览 65 页，其中 46–50 页被反复查看，先提取了无关的第 53 页，再找到第 39 页。最终 4 条证据中 2 条无关。
- **Direct LLM**：一次调用即给出正确答案。

## 局限

- 目前每个条件只运行一次，temperature 为 1.0，开销差异需要重复实验确认。
- Native 与 Full History 的差别同时包含“是否有历史答案”。Native 的检索是完成任务所必需的。
- Direct LLM 没有文档，只用于说明模型本身能否从历史中读出答案。

## 文件

- `config/`：Baseline 配置、实验定义和预注册的评价标准。
- `scripts/`：`harness.py` 为公共执行与记录代码，`run_exp2.py` 运行实验，`review_exp2.py` 评分并生成审查页面。
- `metrics.csv`：每次运行的指标。
- `review/`：审查页面。
- `runner_logs/`：终端输出。
- `runs/exp2_evidence_bottleneck/trial_XX/<condition>/`：`input.json`、`result.json`、`decisions.json`（每步可用动作和证据状态）、`trace.json`、`evidence_store.json`、`state.json`、`llm_calls.json`（每次调用的请求、回复、推理和 token）、`agent.log`。

`llm_calls.json` 中的图片数据以哈希代替。图片缓存未上传。

## 复现

```bash
export DASHSCOPE_API_KEY=...
python scripts/run_exp2.py --trial 2
python scripts/review_exp2.py
```

脚本按实验根目录定位文件。DocPilot 源代码和预处理文档可通过 `DOCPILOT_ROOT` 和 `DOCPILOT_MINERU_DIR` 指定。每次运行使用独立的工作目录，不共享缓存；已有结果的 trial 编号不能重复使用。
