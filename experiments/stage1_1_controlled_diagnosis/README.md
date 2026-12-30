# Stage 1.1：Controlled Failure Diagnosis

通过控制变量实验，验证 Stage 1 中观察到的跨轮知识丢失、证据复用受限和已纠正知识重复丢失。本阶段不引入 Memory Module。

## 进度

| 实验 | 状态 |
|---|---|
| Experiment 2：Evidence Bottleneck | 已完成三次独立试验，结果已冻结 |
| Experiment 2b：Historical Evidence Replay | 已通过审核，结果已冻结 |
| Experiment 2c：Evidence Sufficiency | 已完成 6 次 pilot，等待审核 |
| Experiment 1：Semantic Knowledge Loss | 未开始 |
| Experiment 3：Verified Knowledge Reuse | 未开始 |

[Experiment 2 三次试验审查页](review/exp2_three_trials.md) · [Trial 01 原始审查页](review/exp2_evidence_bottleneck.md) · [Experiment 2b](exp2b_historical_evidence_replay/README.md) · [Experiment 2c](exp2c_evidence_sufficiency/README.md)

## 固定条件

- DocPilot 源代码保持 `b8eb724`，未修改。
- 模型 `qwen3.7-plus`，Baseline 参数见 `config/baseline.yaml`，API key 从环境变量 `DASHSCOPE_API_KEY` 读取。
- 预处理文档与 Stage 0、Stage 1 相同。
- Stage 0 和 Stage 1 的结果已冻结，见 [`../FROZEN.md`](../FROZEN.md)。
- Trial 01 的原始结果、预注册配置和审查页保持冻结，见 `config/exp2_trial01_freeze.sha256`。

## Experiment 2 设计

三个条件使用同一段固定历史（Case 04 的前三轮），历史答案已对照第 39 页资产负债表核实。为了能评价精度，第 1 轮加入了“所有比率以百分比表示并保留两位小数”的要求。目标问题是 `What was the ratio under Scenario A?`，预期答案 22.72%。

- **Native DocPilot**：原版 `conversation_to_question`，只含历史用户消息。
- **Full History DocPilot**：全部历史用户消息和助手答案。
- **Direct LLM Diagnostic**：与 Full History 完全相同的输入，直接调用一次模型，不经过 Agent，也不提供文档。

评价标准在运行前写入 `config/exp2_evidence_bottleneck.json`，校验值见 `config/exp2_preregistration.sha256`。重复试验协议单独登记在 `config/exp2_repeat_protocol.json`。

| Trial | Seed | 状态 |
|---|---|---|
| 01 | 7 | 冻结，未重跑 |
| 02 | 17 | 已完成 |
| 03 | 27 | 已完成 |

除 seed 外，模型参数、固定历史、目标问题和三个对照条件均与 Trial 01 相同。每次运行使用独立工作目录，不读取前一次实验结果。

## 三次试验结果

| 条件 | 正确率 | Total Tokens 均值 ± 标准差 | Cached Tokens 均值 ± 标准差 | 调用均值 | 耗时均值 | 首步识别当前答案 | 强制文档检索 |
|---|---|---|---|---|---|---|---|
| Native DocPilot | 3/3 | 112,820 ± 51,950 | 2,496 ± 1,199 | 22.3 | 340 s | 0/3 | 3/3 |
| Full History DocPilot | 3/3 | 73,531 ± 20,392 | 1,536 ± 880 | 16.0 | 247 s | 3/3 | 3/3 |
| Direct LLM Diagnostic | 3/3 | 552 ± 71 | 0 ± 0 | 1.0 | 7 s | 3/3 | 0/3 |

标准差为样本标准差（n−1）。

- 九次运行全部答对 22.72%。
- 人工核对后，Full History 三次都在首步把 22.72% 识别为当前问题的答案，而不只是复述历史数值。Native 三次都没有识别出该答案，因为输入中没有历史助手回复。
- 六个 DocPilot 运行开始时 Evidence Store 都为空，唯一可用动作是 `navigate`。Full History 在已经知道答案后仍被强制检索文档。
- Full History 重新取得的第 39 页资产负债表记为相关证据。Retrieval Necessity 单独记为 `not_necessary`。Native 的检索记为 `necessary`；其中 Trial 01 有 2 条无关证据，Trial 02 有 1 条无关证据（目录页）。
- Direct LLM 三次都一次调用答对，说明模型本身能从完整历史中读出答案。

## 局限

- 每个条件三次独立运行，temperature 为 1.0，开销波动仍然较大。
- Native 与 Full History 的差别同时包含“是否有历史答案”。Native 的检索是完成任务所必需的。
- Direct LLM 没有文档，只用于说明模型本身能否从历史中读出答案。
- Cached Tokens 来自接口返回的 prompt cache 计数，不是实验之间共享的本地缓存。

## 文件

- `config/`：Baseline 配置、实验定义、预注册评价标准、Trial 01 冻结清单和重复试验协议。
- `scripts/`：`harness.py` 为公共执行与记录代码，`run_exp2.py` 运行实验，`review_exp2.py` 评分并生成三次试验审查页。
- `metrics.csv`：九次运行的指标。`metrics_trial01.csv` 保留 Trial 01 当时的指标表。
- `review/`：审查页面和人工首步核对记录。
- `runner_logs/`：终端输出。
- `runs/exp2_evidence_bottleneck/trial_XX/<condition>/`：`input.json`、`result.json`、`decisions.json`、`trace.json`、`evidence_store.json`、`state.json`、`llm_calls.json`、`agent.log`。

`llm_calls.json` 中的图片数据以哈希代替。图片缓存未上传。

## 复现

```bash
export DASHSCOPE_API_KEY=...
python scripts/run_exp2.py --trial 2
python scripts/run_exp2.py --trial 3
python scripts/review_exp2.py
```

Trial 01 已被冻结，脚本会拒绝重跑。脚本按实验根目录定位文件。DocPilot 源代码和预处理文档可通过 `DOCPILOT_ROOT` 和 `DOCPILOT_MINERU_DIR` 指定。
