# PDF 与 qa.jsonl 核对

核对日期：2026-12-31。页码为 PDF 页码。标准答案以 PDF 原文和图表为准。

## 文档概况

| 文档 | PDF 页数 | 文本抽取 | 图表题核对方式 |
|---|---|---|---|
| RAPTOR `2401.18059v1.pdf` | 23 | 23 页均可抽取文本 | 第 2、5、6、7 页渲染后核对图 |
| Pew Hispanic Identity Report | 32 | 32 页均可抽取文本 | 第 5、9、10、21、26 页渲染后核对图和表 |
| `NYSE_XOM_2020.pdf` | 148 | 148 页均可抽取文本 | 第 29、30、34、116、147 页渲染后核对表 |

文件名是 `2401.18059v1.pdf`，当前文件为 23 页。

## RAPTOR

| 题目 | qa.jsonl 答案 | 核对结果 | 证据 |
|---|---|---|---|
| q69 Figure 4 两问共同检索的节点 | `[16, 19, 25]` | 图中同时带有两问边框的节点是 **11、16、19、25** | PDF 第 7 页。橙色边框表示问题 1，粉色边框表示问题 2。节点 11 同时具有两种边框。qa.jsonl 漏了 11。 |
| q70 Figure 3 坐标轴 | Context Length，F1 | 一致 | PDF 第 6 页 |
| q71 伪代码行数更多的算法 | Collapsed Tree Algorithm | 一致。Algorithm 1 共 13 行，Algorithm 2 共 17 行 | PDF 第 18–19 页 |
| q72 出现在多个 cluster 的颜色 | green，yellow | 一致。绿色节点 3 出现在左右两个 cluster，黄色节点 5 出现在左、中两个 cluster | PDF 第 2 页 Figure 1 |
| q73 出现在全部三个 cluster 的颜色 | `[]` | 一致 | PDF 第 2 页 |
| q74 聚类模型及挑战 | Gaussian Mixture Models；high dimensionality | 一致 | PDF 第 3–4 页 |
| q75 tree traversal 第 5 步对应伪代码 | `Slayer ← sorted(top k)[:k].nodes` | 一致 | 步骤在第 5 页，伪代码在第 18 页 |

本阶段 Case 另外使用、并已在 PDF 中核对的事实：

- 第 3 页：语料切分为长度 100 的片段；嵌入模型为 SBERT `multi-qa-mpnet-base-cos-v1`。
- 第 4 页：摘要模型为 `gpt-3.5-turbo`；约 4% 的摘要含轻微幻觉。
- 第 6 页：主实验 collapsed tree 使用 2000 maximum tokens。
- 第 7 页 Table 1：SBERT with RAPTOR 的 METEOR 为 19.20%，SBERT without RAPTOR 为 18.15%，差值 1.05 个百分点。
- 第 8 页 Table 2：SBERT with RAPTOR 的 QuALITY accuracy 为 56.6%。
- 第 9 页 Table 7：RAPTOR + GPT-4 的 QuALITY test-set accuracy 为 82.6%。

## Pew

qa.jsonl 的 `evidence_pages` 与 PDF 页码一致。

| 题目 | qa.jsonl 答案 | 核对结果 | 证据 |
|---|---|---|---|
| q496 最小柱 | 3 | 一致。最小柱是 Foreign born 的 Non-Hispanic，值为 3 | PDF 第 5 页，印刷页 4 |
| q497 橙色柱平均值 | 21 | 数值一致。四根 Non-Hispanic 柱为 3、8、23、50，平均 21。图例写的是 Non-Hispanic，柱为金黄色 | PDF 第 5 页 |
| q498 最大样本量组 | Foreign born (excl. PR) | 一致。该组 795，总样本 1,500 | PDF 第 26 页，印刷页 25 |
| q499 Foreign born 最常用原籍国名称 | 65% | 一致 | PDF 第 10 页，印刷页 9。第 9 页给出身份标签的引入文字 |
| q500 Third or higher generation 柱颜色 | Gray | 一致 | PDF 第 9 页 |
| q501 三代 Latinos 中 all or most friends 为 Latino 的平均比例 | 56.34% | 图表公布值为 77、55、37，平均 56.333...%，保留两位小数为 **56.33%** | PDF 第 21 页，印刷页 20。正文也写第二代降至 55%。 |

同一张第 5 页图还给出 Hispanic 柱：Foreign born 97，Second generation 92，Third generation 77，Fourth or higher generation 50。

## Exxon Mobil

`60_qa.jsonl` 没有页码。下列页码为 PDF 页码。

| 题目 | qa.jsonl 答案 | 核对结果 | 证据 |
|---|---|---|---|
| non-U.S. pension 长期回报率是否高于上年 | No, it remained the same. 证据句写 4.60 与 4.60 | “没有上升”成立，但 non-U.S. Pension Benefits 的比率是 **2020 年 4.10、2019 年 4.10**。4.60 是 Other Postretirement Benefits 在这两年的比率 | PDF 第 116 页，印刷页 96 |
| bitumen 平均生产成本是否变化 | Yes。2019 年 24.18，2020 年 19.22 | 一致 | PDF 第 30 页，印刷页 10 |
| 股票代码 | XOM | 一致 | PDF 第 147 页 |
| 2018 到 2020 年 total liquids production | 从 2,266 增至 2,349，增加 83 | 一致。单位为 thousands of barrels daily | PDF 第 29 页，印刷页 9 |
| 2020 年末美国 consolidated subsidiaries 净井数 | 741 | 数值对应第 34 页 Year-End 2020、United States、Consolidated Subsidiaries、Net 的 **Wells Drilling = 741**。第 33 页 2020 年美国 consolidated subsidiaries 的 net productive development wells drilled 是 412 | PDF 第 34 页，印刷页 14 |

## 对 Case 设计的影响

- RAPTOR Figure 4 的共同节点以本次核对的 `[11, 16, 19, 25]` 为准。当前 9 个 Case 的目标答案没有使用 q69。
- Pew 朋友比例题不作为目标答案。第 21 页 Case 使用的是已核对的 77%。
- XOM 养老金题不作为目标答案。Knowledge Loss 的间隔问题询问 non-U.S. pension 2020 年比率，预期 4.10。
- XOM 井数问题改用与表格一致的 “year-end 2020 net wells drilling”。
