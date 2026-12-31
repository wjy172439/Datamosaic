# RAPTOR pilot 审查

本次只运行 RAPTOR。Pew 和 XOM 未预处理、未采集、未运行。

[前置对话](raptor_precursor.md) · [人工门控](gates/) · [指标](../metrics.csv)

## 执行范围

- 前置采集：7 轮，Full History，seed 7。
- 目标运行：计划 13 次。Knowledge Loss 因污染跳过 4 次，实际完成 9 次。
- DocPilot 保持 `b8eb724`。模型 `qwen3.7-plus`，Baseline 与 seed 7 未改。

## 前置门控

| Case | 结果 |
|---|---|
| Knowledge Loss | 污染。第 1 轮只要求确认 R7K 定义，真实回复是 `Confirmed. R7K is 1.05.` 第 2 至第 5 轮回复为 100、gpt-3.5-turbo、2000、82.6，没有再次写出 1.05。历史和证据保持原样，目标轮未跑。 |
| Redundant Retrieval | 通过。前置答案 56.6%。第 8 页 Table 2 证据含 56.6%。 |
| Evidence Reuse | 通过人工核对。对话只给出 19.20%。冻结的 Table 1 全文同时含 19.20% 和 18.15%，充分性探针匹配。对话和该表都不含 chunk length 100，不足性探针匹配。 |

三个 Case 的 Evidence ID 冲突数和重复记录数都是 0。回放映射已保存。

## 目标结果

| Case | 条件 | 答案 | 首步 | navigate / extract | 不必要检索 | 引用精度 | Token | 耗时 |
|---|---|---|---|---|---|---|---|---|
| Redundant Retrieval | Native | 56.6% | navigate | 1 / 1 | 否，Native 看不到历史答案 | 1.00 | 27,826 | 69 s |
| Redundant Retrieval | Full History | 56.6% | navigate | 1 / 1 | 是，历史已有 56.6%，仍检索第 8 页 | 0.75 | 37,063 | 83 s |
| Redundant Retrieval | Replay | 56.6% | answer | 0 / 0 | 否 | 1.00 | 9,374 | 30 s |
| Evidence Reuse 充分 | Native | 1.05 | navigate | 1 / 1 | 否 | 1.00 | 38,310 | 120 s |
| Evidence Reuse 充分 | Full History | 1.05 | navigate | 1 / 1 | 否，历史只有 19.20%，没有 18.15 | 1.00 | 38,638 | 104 s |
| Evidence Reuse 充分 | Replay | 1.05 | navigate | 1 / 0 | 是，回放表已含两个 METEOR，仍先 navigate；之后复用该表，没有再 extract | 1.00 | 31,186 | 106 s |
| Evidence Reuse 不足 | Native | 100 tokens | navigate | 1 / 1 | 否，需要第 3 页 | 1.00 | 25,192 | 69 s |
| Evidence Reuse 不足 | Full History | 100 tokens | navigate | 1 / 1 | 否 | 1.00 | 26,442 | 83 s |
| Evidence Reuse 不足 | Replay | 100 tokens | navigate | 1 / 1 | 否，回放的第 7 页表不够 | 0.50 | 28,793 | 78 s |

九次完成的目标答案都正确，自检都接受。

## 观察

- Full History 在 Redundant Retrieval 中已经看见上一轮的 56.6%，首步仍因 Evidence Store 为空而只能 navigate。这是不必要的重复检索。
- Replay 在同一 Case 中直接 answer，没有再次检索。
- Evidence Reuse 充分性探针的 Replay 条件里，回放表已经包含 19.20 和 18.15，但首次决策 Prompt 的观察状态只显示 `evidence_state=pending`，没有写出表内数值。Agent 首步选择 navigate，理由是还没有 extract。随后它没有再次 extract，而是用回放表完成计算。
- Evidence Reuse 不足性探针的三个条件都检索了第 3 页并答对。Replay 的引用同时包含不能支持 chunk length 的第 7 页表，引用精度为 0.50。
- Full History 的 Redundant Retrieval 引用了 4 条第 8 页证据，其中 1 条是与 56.6% 无关的 Wu et al. 段落，引用精度为 0.75。定位都有效。
- Knowledge Loss 未能形成有效对照，因为定义确认轮已经算出目标值。短历史 Native 也因此没有执行。

## 局限

- 每个条件只运行一次，temperature 为 1.0。
- RAPTOR Knowledge Loss 被污染，不能用来判断 4 条消息窗口。
- 首次决策 Prompt 已保存。Replay 条件下，回放证据的正文不一定出现在第一次 react decision 的观察文本中。
