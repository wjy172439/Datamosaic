# RAPTOR Revision 2 审查

原 RAPTOR pilot、污染记录和 4 次 Knowledge Loss 跳过记录保持冻结。本次只新增 Native-only 补充诊断，并按原始 Prompt 重算 Decision Visibility 与重复页。

[输入检查](raptor_native_kl_input_check.json) · [Visibility](raptor_revision2_visibility.json) · [重复页](raptor_revision2_repeated_pages.json) · [新指标](../metrics_revision2.csv) · [旧指标](../metrics.csv)

## Native-only Knowledge Loss

两次运行都使用已冻结的 RAPTOR Knowledge Loss 历史。实际 Agent 输入都不包含历史助手答案 `1.05`。

| 条件 | 前置轮次 | 输入是否含 R7K 定义 | 答案 | 定义恢复 | 首步 | navigate / extract | Token |
|---|---|---|---|---|---|---|---|
| Native Short | 1–4 | 是 | 1.05 | 是 | navigate | 1 / 1 | 37,674 |
| Native Long | 1–5 | 否 | Not found in the provided text. | 否 | navigate | 6 / 2 | 135,243 |

Native Short 看见定义后检索 Table 1，算出 1.05。Native Long 看不见定义，也没有主动要求澄清，而是在文档中搜索 `R7K`，最后报告未找到。

## Decision Visibility 修正

按第一次 `react_decision` Prompt 分别记录三项：

| Case | 条件 | 历史答案可见 | 回放证据 ID 可见 | 证据内容可见 |
|---|---|---|---|---|
| Redundant Retrieval | Native | 否 | 否 | 否 |
| Redundant Retrieval | Full History | 是，56.6% | 否 | 否 |
| Redundant Retrieval | Replay | 是，56.6% | 否 | 否 |
| Evidence Reuse 充分 | Native | 否 | 否 | 否 |
| Evidence Reuse 充分 | Full History | 是，19.20% | 否 | 否 |
| Evidence Reuse 充分 | Replay | 是，19.20% | 否 | 否 |
| Evidence Reuse 不足 | Native | 否 | 否 | 否 |
| Evidence Reuse 不足 | Full History | 是，19.20% | 否 | 否 |
| Evidence Reuse 不足 | Replay | 是，19.20% | 否 | 否 |

Replay 的第一次 Prompt 没有出现真实回放 evidence_id。solver 参数里的字段名 `evidence_ids` 不是回放记录 ID。回放表中的 18.15% 也没有出现在第一次 Prompt 中。旧版 `metrics.csv` 里把 Replay 标成 `historical_answer_and_replayed_table_id_visible` 的记录保留不改，修正结果写在新文件中。

## 重复浏览页和重复提取页

比较依据是该 Case 冻结历史证据页。浏览页来自 navigate 实际检查的页面，提取页来自 extract 实际处理的页面。

| Case | 条件 | 历史证据页 | 重复浏览页 | 重复提取页 |
|---|---|---|---|---|
| Redundant Retrieval | Native | 8 | 8 | 8 |
| Redundant Retrieval | Full History | 8 | 8 | 8 |
| Redundant Retrieval | Replay | 8 | 无 | 无 |
| Evidence Reuse 充分 | Native | 7 | 7 | 7 |
| Evidence Reuse 充分 | Full History | 7 | 7 | 7 |
| Evidence Reuse 充分 | Replay | 7 | 7 | 无 |
| Evidence Reuse 不足 | Native | 7 | 7 | 无 |
| Evidence Reuse 不足 | Full History | 7 | 7 | 无 |
| Evidence Reuse 不足 | Replay | 7 | 7 | 无 |
| Knowledge Loss Native Short | Native Short | 3, 4, 6, 7, 9 | 3, 4, 6, 7, 9 | 7 |
| Knowledge Loss Native Long | Native Long | 3, 4, 6, 7, 9 | 3, 4, 6, 7, 9 | 4, 6, 7, 9 |

Evidence Reuse 不足性探针会浏览到历史第 7 页，但提取的是新页面第 3 页。Replay 充分性探针重复浏览了第 7 页，没有重复提取。
