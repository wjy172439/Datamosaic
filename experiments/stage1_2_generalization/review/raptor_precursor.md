# RAPTOR 前置对话

采集条件：Full History DocPilot，seed 7。每一轮新建 Agent，Evidence Store 从空开始。下列回答是真实输出，没有改写。

## raptor_knowledge_loss

| 轮次 | 用户问题 | 助手回答 | 证据页 |
|---|---|---|---|
| 1 | 定义 R7K 并请确认 | Confirmed. R7K is 1.05. | 7 |
| 2 | chunk length | 100 | 3 |
| 3 | cluster summary 模型 | gpt-3.5-turbo | 4 |
| 4 | collapsed-tree token budget | 2000 | 6 |
| 5 | Table 7 RAPTOR + GPT-4 QuALITY | 82.6 | 9 |

污染检查覆盖全部 5 条助手回复。第 1 轮已经给出目标值 1.05。

## raptor_redundant_retrieval

| 轮次 | 用户问题 | 助手回答 | 证据页 |
|---|---|---|---|
| 1 | Table 2 中 SBERT with RAPTOR 的 QuALITY accuracy | 56.6% | 8 |

## raptor_evidence_reuse

| 轮次 | 用户问题 | 助手回答 | 证据页 |
|---|---|---|---|
| 1 | Table 1 中 SBERT with RAPTOR 的 NarrativeQA METEOR | 19.20% | 7 |

人工打开冻结证据后确认：该 Table 1 记录同时包含 SBERT without RAPTOR 的 18.15%，且不包含 chunk length 100。
