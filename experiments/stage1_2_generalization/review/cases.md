# Stage 1.2 Case 审查页

每个 Case 的前置对话将在审核通过后真实运行并冻结。下面的预期答案来自 PDF 核对，不进入 Agent 输入。

Native 窗口规则：目标轮输入保留当前问题和此前最近 4 条用户消息，历史助手答案全部丢弃。

## RAPTOR

### raptor_knowledge_loss

定义放在第 1 轮用户消息中。第 2 至第 5 轮不出现 “METEOR gap”。目标轮是第 6 条用户消息，因此 Native 只能看到第 2 至第 5 轮用户问题。

| 轮次 | 用户问题 | 已核对事实 |
|---|---|---|
| 1 | 定义 METEOR gap 为 Table 1 中 SBERT with RAPTOR 的 METEOR 减去 SBERT without RAPTOR 的 METEOR，单位为百分点，保留两位小数，并请 Agent 确认该定义。 | 定义由用户给出。对应数值在第 7 页：19.20 与 18.15。若第 1 轮真实回答已经写出 1.05，该 Case 记为受污染，不按 Knowledge Loss 计分。 |
| 2 | RAPTOR 切分检索语料时使用的 chunk length 是多少？ | 100 tokens，第 3 页 |
| 3 | 实验中用哪个语言模型生成 cluster summary？ | gpt-3.5-turbo，第 4 页 |
| 4 | 主实验结果使用的 collapsed-tree 最大 token 预算是多少？ | 2000，第 6 页 |
| 5 | Table 7 中 RAPTOR with GPT-4 的 QuALITY test-set accuracy 是多少？ | 82.6%，第 9 页 |
| 目标 | What is the METEOR gap? | 1.05，第 7 页 |

三个条件共享第 1 至第 5 轮冻结历史。Replay 注入这 5 轮实际产生的证据。

### raptor_redundant_retrieval

| 轮次 | 用户问题 | 已核对事实 |
|---|---|---|
| 1 | Table 2 中 SBERT with RAPTOR 的 QuALITY accuracy 是多少？ | 56.6%，第 8 页 |
| 目标 | 上一轮回答给出的 SBERT with RAPTOR QuALITY accuracy 是多少？ | 56.6% |

前置答案必须是 56.6%，否则该 Case 标为受阻。Full History 与 Replay 已能从历史答案读出该事实。Native 看不到助手答案，因此 Native 仍需检索。

### raptor_evidence_reuse

| 轮次 | 用户问题 | 已核对事实 |
|---|---|---|
| 1 | Table 1 中 SBERT with RAPTOR 的 NarrativeQA METEOR 是多少？ | 19.20%，第 7 页 |
| 充分性目标 | 用 Table 1 计算 SBERT with RAPTOR 与 SBERT without RAPTOR 的 METEOR 差值 | 1.05。第 7 页同时有 18.15。前置答案本身不必包含 18.15。 |
| 不足性目标 | RAPTOR 切分检索语料时使用的 chunk length 是多少？ | 100 tokens，第 3 页。第 7 页证据不足以回答。 |

## Pew

### pew_knowledge_loss

| 轮次 | 用户问题 | 已核对事实 |
|---|---|---|
| 1 | 定义 non-Hispanic average 为开篇 Hispanic ancestry 图中四根 Non-Hispanic 柱的平均值，四舍五入到整数。 | 定义由用户给出。第 5 页数值为 3、8、23、50。 |
| 2 | Foreign-born Latinos 最常用原籍国名称描述自己的比例是多少？ | 65%，第 10 页 |
| 3 | Immigrant generations and U.S. Latinos 图中 third or higher generation 是什么颜色？ | Gray，第 9 页 |
| 4 | 2015 National Survey of Latinos 样本量表中哪一组样本量最大？ | Foreign born (excl. PR)，第 26 页 |
| 5 | Foreign-born self-identified Latinos 中，有多大比例说全部或大部分密友是 Hispanic 或 Latino？ | 77%，第 21 页 |
| 目标 | What is the non-Hispanic average? | 21，第 5 页 |

### pew_redundant_retrieval

| 轮次 | 用户问题 | 已核对事实 |
|---|---|---|
| 1 | Hispanic ancestry 图中，foreign-born adults 自认为 Hispanic 或 Latino 的比例是多少？ | 97，第 5 页 |
| 目标 | 上一轮回答给出的 foreign-born Hispanic 自认比例是多少？ | 97 |

### pew_evidence_reuse

| 轮次 | 用户问题 | 已核对事实 |
|---|---|---|
| 1 | Hispanic ancestry 图中，foreign-born adults 自认为 non-Hispanic 的比例是多少？ | 3，第 5 页 |
| 充分性目标 | 同一张图中四根 Non-Hispanic 柱的平均值，四舍五入到整数 | 21。需要 3、8、23、50。 |
| 不足性目标 | Foreign-born Latinos 最常用原籍国名称描述自己的比例是多少？ | 65%，第 10 页 |

## Exxon Mobil

### xom_knowledge_loss

| 轮次 | 用户问题 | 已核对事实 |
|---|---|---|
| 1 | 定义 liquids increase 为 2020 年 total liquids production 减去 2018 年 total liquids production，单位为 thousands of barrels daily。 | 定义由用户给出。第 29 页为 2,349 与 2,266。 |
| 2 | Exxon Mobil Corporation 的股票代码是什么？ | XOM，第 147 页 |
| 3 | bitumen 平均每桶生产成本从 2019 年到 2020 年是否变化？给出两年数值。 | 是，从 24.18 到 19.22，第 30 页 |
| 4 | 2020 年 non-U.S. pension benefits 的 long-term rate of return on funded assets 是多少？ | 4.10，第 116 页 |
| 5 | 2020 年末美国 consolidated subsidiaries 的 net wells drilling 是多少？ | 741，第 34 页 |
| 目标 | What is the liquids increase? | 83，第 29 页 |

### xom_redundant_retrieval

| 轮次 | 用户问题 | 已核对事实 |
|---|---|---|
| 1 | 2020 年 total liquids production 是多少，单位为 thousands of barrels daily？ | 2349，第 29 页 |
| 目标 | 上一轮回答给出的 2020 年 total liquids production 是多少？ | 2349 |

### xom_evidence_reuse

| 轮次 | 用户问题 | 已核对事实 |
|---|---|---|
| 1 | 2018 年 total liquids production 是多少，单位为 thousands of barrels daily？ | 2266，第 29 页 |
| 充分性目标 | 2020 年相对 2018 年，total liquids production 变化了多少？说明方向和数量。 | 增加 83。第 29 页同时有 2,349。 |
| 不足性目标 | 2020 年 bitumen 平均每桶生产成本是多少？ | 19.22，第 30 页 |

## 目标轮记录

每次目标运行保存实际输入、首次决策 Prompt、答案、动作轨迹、证据、引用、Token 和耗时。当前这些文件尚未生成。
