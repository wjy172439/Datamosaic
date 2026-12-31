# Stage 1.2：跨文档局限性验证

本阶段把 Stage 1 / Stage 1.1 中观察到的跨轮知识丢失、历史信息充分时仍重新检索、以及历史证据复用问题，放到三份新文档上检查。当前只完成 PDF 核对、9 个 Case 的设计和预注册。批量运行尚未开始，等待审核。

[PDF 核对](review/pdf_inspection.md) · [9 个 Case](review/cases.md) · [预注册](config/preregistration.json)

## 状态

| 项目 | 状态 |
|---|---|
| PDF 与 qa.jsonl 核对 | 已完成 |
| 9 个 Case 设计 | 已完成，等待审核 |
| 预注册 | 已写入 `config/preregistration.json` |
| MinerU 预处理 | 未开始 |
| 前置对话采集 | 未开始 |
| 目标轮次运行 | 未开始 |

## 文档

| 文档 | 文件 | PDF 页数 | 对应题目 |
|---|---|---|---|
| RAPTOR | `2401.18059v1.pdf` | 23 | `qa.jsonl`，q69–q75 |
| Pew Hispanic Identity | `Pew-Research-Center_Hispanic-Identity-Report_12.20.2017.pdf` | 32 | `qa.jsonl`，q496–q501 |
| Exxon Mobil 2020 | `NYSE_XOM_2020.pdf` | 148 | `60_qa.jsonl`，5 题 |

页码一律使用 PDF 页码，从 1 开始。Pew 从 PDF 第 2 页起，印刷页码等于 PDF 页码减 1。XOM 正文印刷页码与 PDF 页码不同，评分时以 PDF 页码为准。

## 固定条件

- DocPilot 源代码保持 `b8eb724`，本阶段不修改。
- 模型 `qwen3.7-plus`，参数见 `config/baseline.yaml`，seed 为 7，temperature 为 1.0。
- API key 只从环境变量 `DASHSCOPE_API_KEY` 读取。
- 三个条件共享同一段冻结的真实前置对话和证据。预期答案、核对页码和评分说明不进入 Agent 输入。

## Case 与条件

每份文档各有三个 Case：

1. **Knowledge Loss**：第 1 轮由用户给出定义，随后 4 轮提出其他问题，目标轮要求使用该定义。Native 的输入只保留最近 4 条历史用户消息，因此定义会落在窗口之外。
2. **Redundant Retrieval**：前置轮已经得到并回答了一个文档事实。目标轮要求再次给出同一事实。
3. **Evidence Reuse**：前置轮取得一页证据。充分性探针要求用该页上尚未被问到的数字完成新计算；不足性探针要求另一页上的事实。

每个目标轮运行三个条件：

- **Native DocPilot**：原版 `conversation_to_question`。
- **Full History DocPilot**：完整的历史用户消息和助手答案。
- **Full History + Historical Evidence Replay**：与 Full History 相同的文本，并在首次决策前注入该 Case 前置轮实际产生的证据。

前置对话在审核通过后，用 Full History DocPilot 每个 Case 采集一次。每一轮仍新建 Agent，Evidence Store 从空开始。采集到的用户消息、助手答案和证据随后冻结。三个目标条件不再重跑前置轮。

计划规模：21 个前置轮次，36 次目标运行。Evidence Reuse 的每个 Case 含充分性、不足性两个探针。

## 评价

目标轮记录正确率、navigate / extract 次数、重复检索页、Token、耗时、证据是否支持答案，以及首次决策 Prompt。引用页能否定位到原文，与引用内容是否支持答案，分开记录。

若作为既定事实的前置答案与 PDF 不符，保留真实回答，将该 Case 标为受阻，不改写助手答案。

## 文件

- `config/cases.json`：9 个 Case 的前置问题、目标问题和已核对答案。
- `config/pdf_verification.json`：PDF 核对结果，以及与 qa.jsonl 不一致的条目。
- `config/preregistration.json`：运行前固定的条件、流程和评分规则。
- `config/baseline.yaml`：与 Stage 1.1 相同的 Baseline 配置。
- `review/`：PDF 核对页和逐 Case 审查页。
- `metrics.csv`：目前只有表头。
- `runs/`、`runner_logs/`：运行后写入。

## 审核后再执行

审核通过前不预处理这三份文档，不采集前置对话，也不运行目标轮次。
