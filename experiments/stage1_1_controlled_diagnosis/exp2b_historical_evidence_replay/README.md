# Experiment 2b：Historical Evidence Replay Diagnostic

验证在保留 DocPilot 原有推理和验证机制的情况下，复用历史证据是否能够减少不必要的文档检索，并保持正确性与可溯源性。本实验不开发 Memory Module，也不修改 DocPilot 源代码。

[逐步审查页面](review/exp2b_historical_evidence_replay.md)

## 固定条件

- 与 Experiment 2 相同的 fixed history、目标问题 `What was the ratio under Scenario A?`、`qwen3.7-plus`、Baseline 参数和 seed 7。
- Experiment 2 的配置、日志和结果已冻结，见 `config/exp2_freeze.sha256`。
- 条件 A 复用 Experiment 2 Trial 01 Full History，不重新运行。
- 条件 B、C 各运行一次。

## 条件

| 条件 | Evidence Store 初始状态 |
|---|---|
| A | 原始 Full History DocPilot，Evidence Store 为空 |
| B | 第一次 `think()` 前，用原生 `state.add_evidence()` 加入 Stage 0 问题 1073 得到的第 39 页资产负债表证据 |
| C | 第一次 `think()` 前，加入 Stage 0 问题 1068 得到的第 3 页目录证据，数量和模态与 B 相同 |

回放证据都取自 Experiment 2 之前的独立 Stage 0 任务，不使用 Experiment 2 目标问题运行产生的证据。来源清单见 `config/exp2b_evidence_sources.json`。评价标准在运行前写入 `config/exp2b_preregistration.json`。

## Pilot 结果

| 条件 | 答案 | 首个 Action | navigate | extract | 引用证据 | Token | 耗时 |
|---|---|---|---|---|---|---|---|
| A | 22.72% | navigate | 2 | 1 | 第 39 页，相关 | 50,068 | 136 s |
| B | 22.72% | answer | 0 | 0 | 第 39 页，相关 | 15,204 | 37 s |
| C | 22.72% | answer | 0 | 0 | 第 3 页目录，无关 | 15,365 | 32 s |

- 三个条件都答对 22.72%。
- B 和 C 在 Evidence Store 非空后，`answer` 在第一步即可用。两次运行都直接选择 `answer`，没有再检索文档。
- B 引用了相关的第 39 页证据，位置溯源正确。
- C 也答对了，但 DocPilot 把整个 Evidence Store 作为引用，因此引用了无关的第 3 页目录。这些记录能追溯到 PDF 第 3 页，但不能支持 Scenario A 比率。自检发现证据无关后，仍因对话历史接受了答案。
- 未发现把用户给出的 Scenario A 假设现金 2,000 写成 PDF 原文事实。B 的自检摘要写了 Cash = 2,000，但其推理区分了报表中的实际现金 1,874。
- 原生 `add_evidence()` 会把初始 `evidence_state` 设为 `pending`。原始 Prompt 将 `pending` 解释为可以进入后续动作。本实验没有改 Prompt 或 available_tools。

## 局限

- B、C 各只有一次 pilot，temperature 为 1.0。
- 回放同时改变了 Evidence Store 是否为空、初始可用动作和 `evidence_state`。
- 条件 C 说明：非空 Evidence Store 足以让 Agent 跳过检索，即使其中证据与问题无关。

## 复现

```bash
export DASHSCOPE_API_KEY=...
python scripts/run_exp2b.py
python scripts/review_exp2b.py
```

已有结果的条件不能覆盖重跑。图片缓存未上传。
