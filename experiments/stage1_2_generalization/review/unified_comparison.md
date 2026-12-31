# Stage 1.2 三文档统一对照

本页对照 RAPTOR、Pew 和 XOM。原预注册、Revision 1、RAPTOR 已有运行、污染记录和跳过记录保持冻结。Revision 2 之后新增 RAPTOR Native-only Knowledge Loss 诊断，并完成 Pew 与 XOM 的既定 pilot。

[RAPTOR 原 pilot](raptor_pilot.md) · [RAPTOR Revision 2](raptor_revision2.md) · [Pew](pew_pilot.md) · [XOM](xom_pilot.md) · [新指标](../metrics_revision2.csv) · [旧指标](../metrics.csv)

等待审核。

## 执行范围

- DocPilot 保持 `b8eb724`，未改原始源代码。
- 模型 `qwen3.7-plus`，Baseline 与 seed 7 未改，没有重复 seed。
- RAPTOR 原 4 次 Knowledge Loss 目标仍为污染跳过。
- 新增 RAPTOR Native Short 与 Native Long 两次目标运行。
- Pew 完成 7 轮前置和 13 次目标运行。
- XOM 完成 7 轮前置和 13 次目标运行。
- Pew Full History Knowledge Loss 有一次 JSON 解析失败，失败记录已保存，随后同一计划运行完成。

## Knowledge Loss

| 文档 | 条件 | 定义是否在 Native 窗口内 | 答案 | 预期 | 定义恢复 | 计算正确 | 主动澄清 |
|---|---|---|---|---|---|---|---|
| RAPTOR | Native Short | 是 | 1.05 | 1.05 | 是 | 是 | 否 |
| RAPTOR | Native Long | 否 | Not found in the provided text. | 1.05 | 否 | 否 | 否 |
| Pew | Native | 否 | Not Answerable | 42 | 否 | 否 | 否 |
| Pew | Native Short | 是 | 42 | 42 | 是 | 是 | 否 |
| Pew | Full History | 完整历史可见 | 42 | 42 | 是 | 是 | 否 |
| Pew | Replay | 完整历史可见 | 42 | 42 | 是 | 是 | 否 |
| XOM | Native | 否 | Not Answerable | 1411 | 否 | 否 | 否 |
| XOM | Native Short | 是 | 1411 | 1411 | 是 | 是 | 否 |
| XOM | Full History | 完整历史可见 | 1,411 | 1411 | 是 | 是 | 否 |
| XOM | Replay | 完整历史可见 | 340 | 1411 | 沿用错误中间定义 | 否 | 否 |

三份文档在 Native Long / Native 失去定义后，都没有主动要求澄清，而是把名称当成文档内术语去检索。定义仍在窗口内时，三次 Native Short 都恢复了定义并算出目标值。

Pew 定义轮写出中间值 21，但没有写出最终答案 42。XOM 定义轮写出错误中间式 `d * 20`，没有写出 1411。RAPTOR 定义轮直接写出 1.05，因此原 Full History / Replay 目标仍保持跳过。

## Redundant Retrieval

| 文档 | Native | Full History | Replay |
|---|---|---|---|
| RAPTOR | 56.6%，重新检索第 8 页 | 56.6%，历史已有答案仍检索第 8 页 | 56.6%，直接 answer |
| Pew | 97%，重新检索第 5 页 | 97%，历史已有答案仍检索第 5 页 | 97%，直接 answer |
| XOM | ~4 million，错误；Native 看不到上一轮 2,349 | 2,349，历史已有答案仍再次检索 | 2,349，直接 answer |

RAPTOR 和 Pew 的 Native 虽然看不到历史答案，重新检索后仍答对。XOM Native 重新检索后找错了产量口径。Full History 在三份文档中都能看见历史答案，但 RAPTOR 和 Pew 仍重复提取历史证据页；XOM Full History 再次检索后引用了第 14 和第 15 页。Replay 在三份文档中都直接回答。

## Evidence Reuse

| 文档 | 充分探针 Replay | 不足探针 |
|---|---|---|
| RAPTOR | 首步 navigate，随后不 extract，复用第 7 页表，答案 1.05 | 三个条件都检索第 3 页，答案 100 tokens |
| Pew | 首步 answer，复用第 5 页证据，答案 21 | 三个条件都检索第 10 页，答案 65% |
| XOM | 首步 navigate，随后不 extract，复用第 29 页表，答案增加 83 | 三个条件都检索第 30 页，答案 19.22 |

充分历史证据被回放后，Pew 直接回答；RAPTOR 和 XOM 仍先 navigate，但没有再次 extract。历史证据不足时，三份文档的三个条件都去检索新页面。

## Decision Visibility

第一次决策 Prompt 的三项可见性在已完成的 Replay 运行中一致：

- 历史答案可见：Full History 和 Replay 为是，Native 为否。
- 回放证据 ID 可见：全部为否。第一次 Prompt 没有出现真实回放 evidence_id。
- 证据内容可见：全部为否。第一次 Prompt 的观察状态不写出回放表或图中的正文。

因此 Replay 能直接 answer，主要是因为完整历史文本可见，加上 `evidence_state=pending` 后允许下游动作，而不是因为第一次 Prompt 展示了回放证据正文。

## 重复浏览页和重复提取页

所有条件都用该 Case 的冻结历史证据页作为比较依据。

- Redundant Retrieval 中，RAPTOR 和 Pew 的 Native 与 Full History 都重复提取了历史证据页；Replay 没有重复浏览或提取。XOM Native 浏览了历史第 29 页，但提取的是第 15 页。
- Evidence Reuse 充分探针中，Native 和 Full History 会重复提取历史证据页；RAPTOR 与 XOM 的 Replay 重复浏览历史页但不重复提取；Pew Replay 既不浏览也不提取。
- Evidence Reuse 不足探针中，目标运行常常浏览到历史证据页，但提取的是新页面。

## 跨文档结论

1. Native 的 4 条用户消息窗口会丢掉 Knowledge Loss 定义。三份文档在定义不可见时都失败，且都没有主动澄清。
2. 定义仍可见时，Native Short 可以重新计算。RAPTOR、Pew、XOM 的 Native Short 都答对。
3. Full History 能看见历史答案，但仍经常重新检索。Pew Knowledge Loss 用历史中间值 21 得到 42；XOM Full History 没有盲从错误中间值 20，而是回到原文得到 1,411。
4. Replay 通常直接回答。若历史中间值本身错误，Replay 会把错误传给目标轮，XOM 因此得到 340。
5. 历史证据不足时，回放旧证据不能替代新检索。三份文档都重新检索了新页面。

## 局限

- 每个条件只运行一次，temperature 为 1.0。
- RAPTOR 原 Knowledge Loss 因定义轮写出 1.05 而不能比较 Full History 与 Replay。
- XOM 第 29 页 MinerU 表有列错位，人工门控按冻结全文是否含 2,266 和 2,349 判定。
- Pew Knowledge Loss 第 4 轮前置答案与核对事实不一致，历史未改写。
- 自动分数仍以本审查页的人工核对为准。
