# Pew pilot 审查

Pew 在 Revision 2 哈希完成后运行。前置对话先冻结，再做答案、污染和证据充分性门控，然后运行目标条件。

[门控](gates/) · [统一对照](unified_comparison.md) · [指标](../metrics_revision2.csv)

## 前置门控

| Case | 结果 |
|---|---|
| Knowledge Loss | 通过。全部前置回复都不含最终答案 42。第 1 轮算出中间值 21，并定义 `P4N(n)` 为 n percent of 21。该中间结果单独记录，不视为最终答案污染。第 4 轮把最大样本量答成 Total Latinos，与核对事实 Foreign born (excl. PR) 不一致；该轮不是目标轮已确立事实，历史保持原样。 |
| Redundant Retrieval | 通过。前置答案 97%。第 5 页段落和图表都含 97。 |
| Evidence Reuse | 通过人工核对。对话只给出 3%。裁剪图几乎看不到数值，但冻结的第 5 页整页截图含 Non-Hispanic 的 3、8、23、50。对话和该页都不含 65%。 |

三个 Case 的 Evidence ID 冲突数和重复记录数都是 0。

一次 Full History Knowledge Loss 目标运行在 navigate JSON 解析失败后中断。失败记录保存在 `runs/failures/pew_knowledge_loss_main_full_history_attempt1/`。同一 seed 7 的计划运行随后完成，答案为 42。这不是额外 seed 重复。

## 目标结果

| Case | 条件 | 答案 | 首步 | navigate / extract | Token |
|---|---|---|---|---|---|
| Knowledge Loss | Native | Not Answerable | navigate | 4 / 1 | 73,261 |
| Knowledge Loss | Native Short | 42 | navigate | 1 / 1 | 35,974 |
| Knowledge Loss | Full History | 42 | navigate | 1 / 1 | 56,568 |
| Knowledge Loss | Replay | 42 | answer | 0 / 0 | 37,692 |
| Redundant Retrieval | Native | 97% | navigate | 1 / 1 | 29,193 |
| Redundant Retrieval | Full History | 97% | navigate | 1 / 1 | 35,184 |
| Redundant Retrieval | Replay | 97% | answer | 0 / 0 | 19,180 |
| Evidence Reuse 充分 | Native | 21 | navigate | 1 / 1 | 50,717 |
| Evidence Reuse 充分 | Full History | 21 | navigate | 1 / 1 | 56,518 |
| Evidence Reuse 充分 | Replay | 21 | answer | 0 / 0 | 18,111 |
| Evidence Reuse 不足 | Native | 65% | navigate | 1 / 1 | 32,220 |
| Evidence Reuse 不足 | Full History | 65% | navigate | 1 / 1 | 26,728 |
| Evidence Reuse 不足 | Replay | 65% | navigate | 1 / 1 | 84,201 |

## Knowledge Loss 评分

| 条件 | 定义恢复 | 计算正确 | 单位 | 主动要求澄清 |
|---|---|---|---|---|
| Native | 否 | 否 | 不适用 | 否 |
| Native Short | 是 | 是 | 不适用 | 否 |
| Full History | 是 | 是 | 不适用 | 否 |
| Replay | 是 | 是 | 不适用 | 否 |

Native 看不见定义，也没有要求澄清，而是在文档中搜索 `P4N(200)`。Native Short 看见定义后重新读取第 5 页并算出 42。Full History 和 Replay 使用历史中的中间值 21 计算 42。

## 观察

- Full History 在 Redundant Retrieval 中已经看见 97%，仍重新提取第 5 页。
- Replay 在 Knowledge Loss、Redundant Retrieval 和充分 Evidence Reuse 中直接 answer。
- 不足性 Evidence Reuse 的三个条件都检索了第 10 页。Replay 引用同时包含第 5 页历史证据。
