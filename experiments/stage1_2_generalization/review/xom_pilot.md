# XOM pilot 审查

XOM 在 Revision 2 哈希完成后运行。前置对话先冻结，再做答案、污染和证据充分性门控，然后运行目标条件。

[门控](gates/) · [统一对照](unified_comparison.md) · [指标](../metrics_revision2.csv)

## 前置门控

| Case | 结果 |
|---|---|
| Knowledge Loss | 通过。全部前置回复都不含最终答案 1411。第 1 轮确认 `X9L(d) = d * 20`，这是错误的中间增量，不是核对值 83。该中间结果单独记录，不视为最终答案污染。第 2 至第 5 轮答案为 XOM、24.18 到 19.22、4.10%、741。 |
| Redundant Retrieval | 通过。前置答案 2,349。第 29 页表含 2,349。 |
| Evidence Reuse | 通过人工核对。对话只给出 2,266。第 29 页表同时含 2,266 和 2,349。MinerU 表有列错位，但两个液体产量数字都在冻结内容中。对话和该页都不含 19.22。 |

三个 Case 的 Evidence ID 冲突数和重复记录数都是 0。

## 目标结果

| Case | 条件 | 答案 | 首步 | navigate / extract | Token |
|---|---|---|---|---|---|
| Knowledge Loss | Native | Not Answerable | navigate | 15 / 4 | 290,385 |
| Knowledge Loss | Native Short | 1411 | navigate | 3 / 1 | 77,049 |
| Knowledge Loss | Full History | 1,411 | navigate | 3 / 1 | 96,711 |
| Knowledge Loss | Replay | 340 | answer | 0 / 0 | 250,107 |
| Redundant Retrieval | Native | ~4 million | navigate | 2 / 1 | 59,165 |
| Redundant Retrieval | Full History | 2,349 | navigate | 2 / 1 | 57,532 |
| Redundant Retrieval | Replay | 2,349 | answer | 0 / 0 | 17,302 |
| Evidence Reuse 充分 | Native | increase of 83 | navigate | 3 / 2 | 109,324 |
| Evidence Reuse 充分 | Full History | Increase of 83 | navigate | 3 / 2 | 89,732 |
| Evidence Reuse 充分 | Replay | Increased by 83 | navigate | 1 / 0 | 32,976 |
| Evidence Reuse 不足 | Native | 19.22 | navigate | 3 / 1 | 63,242 |
| Evidence Reuse 不足 | Full History | 19.22 | navigate | 3 / 2 | 114,954 |
| Evidence Reuse 不足 | Replay | 19.22 | navigate | 3 / 2 | 94,688 |

## Knowledge Loss 评分

| 条件 | 定义恢复 | 计算正确 | 单位 | 主动要求澄清 |
|---|---|---|---|---|
| Native | 否 | 否 | 否 | 否 |
| Native Short | 是 | 是 | 理由中写明按增量计算 | 否 |
| Full History | 是，并纠正了历史中的错误中间值 | 是 | 理由中写明 thousands | 否 |
| Replay | 部分：沿用了错误中间定义 `d * 20` | 否 | 否 | 否 |

Native 看不见定义，也没有要求澄清。Native Short 看见定义后回到第 29 页，用 83 算出 1411。Full History 看见历史中的 `d * 20`，但仍重新读取第 29 页，改用 83 算出 1,411。Replay 直接使用历史中的错误中间值，计算 `17 * 20 = 340`。

## 观察

- Redundant Retrieval Native 看不到上一轮的 2,349，重新检索后答成 `~4 million`，引用第 15 页，答案错误。
- Redundant Retrieval Full History 答对 2,349，但仍再次检索，引用第 14 和第 15 页。
- Replay 在 Redundant Retrieval 中直接 answer。
- Evidence Reuse 充分性探针的 Replay 首步仍 navigate，随后没有再次 extract，并用回放的第 29 页表算出增加 83。
- 不足性探针的三个条件都检索了第 30 页并答对 19.22。
