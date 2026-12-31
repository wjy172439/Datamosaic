# Stage 1.2 修订后的 Case

原 Case 页保留。本页只记录运行前修订。Knowledge Loss 的自定义指标改为 `R7K`、`P4N`、`X9L`。

## 短历史 Native 对照

每个 Knowledge Loss Case 在完整五轮前置历史之外，增加一次 Native 运行：

- 历史只用冻结前置对话的第 1 至第 4 轮。
- 目标问题与完整历史条件相同。
- 此时定义仍在 Native 的 4 条用户消息窗口内。
- 不重新采集前置对话。

## RAPTOR

| Case | 目标问题 | 预期 |
|---|---|---|
| raptor_knowledge_loss | What is R7K? | 1.05 |
| raptor_redundant_retrieval | What QuALITY accuracy did the previous answer report for SBERT with RAPTOR in Table 2? | 56.6% |
| raptor_evidence_reuse / sufficient | Table 1 METEOR 差值 | 1.05 |
| raptor_evidence_reuse / insufficient | chunk length | 100 tokens |

R7K 的定义仍在第 1 轮用户消息中给出，但名称本身不再提示 METEOR 或 gap。

## Pew 与 XOM

Pew 使用 `P4N`，预期 21。XOM 使用 `X9L`，预期 83。这两份文档本次不采集、不运行。

## 目标运行数

完整设计为 39 次目标运行。RAPTOR pilot 为 13 次：Knowledge Loss 4 次，Redundant Retrieval 3 次，Evidence Reuse 6 次。
