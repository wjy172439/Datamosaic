# Stage 1：Conversational Knowledge Accumulation Case Study

## 逐 Case 审查

每个页面包含该 Case 在三个条件下每一轮的答案、理由、实际输入、执行过程和证据。

- [case01](review/case01.md)
- [case02A](review/case02A.md)
- [case02B](review/case02B.md)
- [case02C](review/case02C.md)
- [case03](review/case03.md)
- [case04](review/case04.md)
- [case05](review/case05.md)

## 原生多轮机制

DocPilot 的命令行入口只有单轮问答。唯一的多轮入口是网页后端 `demo/chat/backend/main.py` 中的 `conversation_to_question`：

- 只保留最近 4 条历史**用户**消息，拼成 `Conversation context: ... Current question: ...`。
- 历史助手答案不会传给 Agent。
- 每一轮都新建 Agent 和 `DocVQAState`，Evidence Store 从空开始。
- 默认配置下，Evidence Store 为空时不能调用 `solver` 和 `answer`。

## 实验设置

三个条件使用同一个未修改的 `ReActAgent`、同一份 MinerU 预处理结果、`qwen3.7-plus` 和原有 Baseline 配置（`config/baseline_config.redacted.yaml`）。条件之间只有传入 Agent 的问题文本不同。

- **Independent QA**：只有当前问题。
- **Native DocPilot**：直接加载原版 `conversation_to_question` 生成输入。网页后端自带的预算和模型参数与 CLI Baseline 不同，这里沿用 CLI Baseline 配置。
- **Full History**：全部历史用户消息和助手答案，按 `User:` / `Assistant:` 拼接。助手答案只包含答案文本，与网页端保存的内容一致。

完全相同的 Agent 输入只执行一次并共享结果，因此各条件的第 1 轮、Case 02 A/B/C 的共同前缀，以及 Independent QA 中重复出现的问题都是同一次运行。共 81 个对话轮次，实际执行 56 次，消耗约 464 万 token。每个条件只运行一次，temperature 为 1.0。

## 目标轮次结果

| Case | 轮次 | 预期 | Independent QA | Native DocPilot | Full History |
|---|---|---|---|---|---|
| case01 | 3 | 21.29% | ✓ 21.29%（8 步, 52k tok） | ✓ 21.29%（8 步, 57k tok） | ✓ 21.29%（12 步, 86k tok） |
| case02A | 2 | 21.29% | ✗ 0.4078（11 步, 95k tok） | ✓ 21.29%（10 步, 80k tok） | ✓ 21.29%（8 步, 55k tok） |
| case02B | 4 | 21.29% | ✗ 0.4078（11 步, 95k tok） | ✓ 21.29%（9 步, 67k tok） | ✓ 21.29%（10 步, 71k tok） |
| case02C | 7 | 21.29% | ✗ 0.4078（11 步, 95k tok） | ✗ Not Answerable（17 步, 314k tok） | ✓ 21.29%（8 步, 54k tok） |
| case03 | 2 | 1.383 | ✓ 1.383（11 步, 96k tok） | ✗ 2.746（8 步, 57k tok） | ✓ 1.383（11 步, 72k tok） |
| case03 | 4 | 1.874 | ✗ 1,874（6 步, 53k tok） | ✓ 1.874（6 步, 46k tok） | ✓ 1.874（6 步, 38k tok） |
| case04 | 2 | 22.72% | ✗ 0.9802873371199465（8 步, 58k tok） | ✓ 0.22722108611679165（10 步, 78k tok） | ✓ 0.23（10 步, 68k tok） |
| case04 | 3 | 21.29% | ✗ Gross profit as a % of revenue: 21.4% (2023),…（7 步, 69k tok） | ✓ 0.2129（15 步, 124k tok） | ✓ 0.21（13 步, 114k tok） |
| case04 | 4 | 22.72% | ✗ 无答案（32 步, 569k tok） | ✓ 0.2272（8 步, 57k tok） | ✓ 0.23（10 步, 82k tok） |
| case05 | 2 | 1383 | ✗ 2,654（10 步, 83k tok） | ✓ 1,383（11 步, 99k tok） | ✗ 2,746（11 步, 82k tok） |
| case05 | 3 | 8802;1383 | ✗ Aggregate market value of common equity held …（5 步, 133k tok） | ✗ Total current assets: $8,802 million; Goodwil…（7 步, 48k tok） | ✗ Total current assets: $8,802 million; Goodwil…（7 步, 52k tok） |
| 条件 | 目标轮次正确 | 全部轮次正确 | 目标轮次步数 | 目标轮次 token | 目标轮次耗时 |
|---|---|---|---|---|---|
| Independent QA | 2/11 | 18/27 | 120 | 1.40M | 3748 s |
| Native DocPilot | 8/11 | 24/27 | 109 | 1.03M | 2818 s |
| Full History | 9/11 | 25/27 | 106 | 0.78M | 2605 s |

Case 04 的问题没有规定输出格式，口径正确但四舍五入为 0.21 / 0.23 的答案记为正确。

## 观察

### Case 01 Evidence Reuse
三个条件都答对 21.29%，也都重新执行了 Navigate、Extract 和 Solver，并重新提取了第 39 页。没有任何条件复用前一轮的证据对象。Full History 已经拿到 8,802 和 1,874，仍用了 6 次 Navigate。Independent QA 数值正确，但理由中把财年写成了 January 29, 2022。

### Case 02 Semantic Knowledge Accumulation
- 第 1 轮 Agent 在用户只要求报告流动资产时，就提前算出了 LQ7。Full History 因此同时拿到定义和现成结果。
- Native 在 A、B 版本正确，在 C 版本失败，因为第 1 轮已超出 4 条用户消息的窗口。它随后搜索了全部 75 页，消耗约 31.5 万 token，最终回答 Not Answerable。
- Full History 三个版本都正确。
- Independent QA 把 LQ7 自行解释为速动比率，自检通过。
- 中间插入的问题没有被 LQ7 定义干扰。

### Case 03 Knowledge Update
Native 和 Full History 都采用了新的 billions 口径。Native 第 2 轮的错误来自 Goodwill 读数，单位换算本身正确。

### Case 04 Knowledge Scope
Native 和 Full History 都正确区分了真实数据与 Scenario A，没有出现假设污染。Full History 第 4 轮在第一次 Navigate 时就判断答案已在历史中、不需要文档页面，但因为没有证据就不能作答，又继续翻页，最后提取了第 53 页的一张无关表格作为支撑证据。

### Case 05 Provenance Reuse
各条件每一轮都重新检索文档。Native 第 2 轮借助第 32 页的说明纠正了表格错位，得到 1,383；第 3 轮这个纠正没有保留，又读成 2,746。

### 共同现象
- **重复检索**：Native 目标轮次浏览的 361 页中有 307 页在此前轮次浏览过，提取的 21 页中有 12 页重复。Full History 分别为 210/399 和 8/12。
- **自检失效**：12 次错误执行中有 11 次通过了自检。
- **预处理干扰**：MinerU 把第 39 页资产负债表的 Goodwill 行错位成 2,746。Case 03 和 Case 05 的多数错误来自这里。
- **来源只在理由里**：要求给出来源时，页码通常只出现在 rationale 中，用户看到的答案往往只有数值。

## 文件
- `review/`：逐 Case 审查页面。
- `metrics.csv`：81 个轮次的逐轮指标。`n_*` 列为各动作次数。
- `cases.json`：Case 定义。
- `config/`：使用的 Baseline 配置，API key 已隐去。
- `scripts/`：执行、统计和生成审查页面的脚本。
- `runner_logs/`：试跑和正式运行的终端输出。
- `runs/conversations/`：每轮的可用历史、实际传入历史、Agent 输入、答案、token 和耗时。
- `runs/executions/<id>/`：`agent.log`、`trace.json`、`evidence_store.json`、`state.json`、`llm_calls.json`、`result.json`。

记录中的路径是运行服务器上的绝对路径。`/data/wangjiayang/docpilot/stage1_case_study/runs/` 对应本目录的 `runs/`，预处理文档对应 [`../bestbuy_2023_10k/runs/environment/`](../bestbuy_2023_10k/runs/environment/)。缩略图和发送给模型的图片缓存未上传，局部放大图保留在各执行目录的 `workspace/extracts/` 中。
