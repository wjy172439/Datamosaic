# Stage 1.2 运行前修订 1

原预注册 `config/preregistration.json` 及其校验值保持不变。本文件和 `config/preregistration_revision1.json` 记录审核后、运行前的修订。

## 修订原因

1. Knowledge Loss 的目标问题原先使用 “METEOR gap”、“non-Hispanic average”、“liquids increase”。这些名称本身带有定义线索。现改为 `R7K`、`P4N`、`X9L`。
2. 每份文档增加一次短历史 Native 对照：只用前置第 1 至第 4 轮，询问同一个目标问题。此时定义仍在原生 4 条用户消息窗口内。不重新采集前置对话。
3. Knowledge Loss 污染检查覆盖全部前置助手回复，确认目标计算结果没有提前出现。
4. Evidence Reuse 的充分性和不足性，必须在真实前置证据冻结后、目标运行前，根据对话和全部证据内容人工确认。页码本身不够。条件不符时标记为受阻或条件不匹配，不改历史、不删证据、不根据目标结果重新分类。
5. 汇总多轮 Evidence Store 时检查 Evidence ID 冲突、重复记录和来源轮次，并保存回放映射。
6. 增加 Definition Recovery、Unnecessary Retrieval、Citation Precision、Decision Visibility。区分合理的再次检索与不必要的重复检索。
7. 全部文档的目标运行数由 36 改为 39。本次只运行 RAPTOR pilot：7 个前置轮次，13 次目标运行。

## 保持不变

- DocPilot `b8eb724`，不修改源代码。
- `qwen3.7-plus`，`config/baseline.yaml`，seed 7。
- 三个主条件共享同一段冻结的真实前置对话和证据。
- 标准答案和评分配置不进入 Agent 输入。
