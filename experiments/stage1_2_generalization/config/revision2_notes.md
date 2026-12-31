# Stage 1.2 Revision 2

RAPTOR pilot 已通过审核。原预注册、Revision 1、已有 RAPTOR 运行、污染记录和跳过记录全部冻结，见 `config/freeze_after_raptor_pilot.json`。本修订不改写这些文件。

## 修订内容

1. 保留 RAPTOR Knowledge Loss 的污染判定，以及 Native、Native Short、Full History、Replay 四次跳过记录。
2. 新增 RAPTOR Native-only Knowledge Loss 补充诊断。直接使用已冻结历史，只新增两次目标运行：
   - Native Short：前置第 1 至第 4 轮
   - Native Long：前置第 1 至第 5 轮
   两次运行使用同一目标问题 `What is R7K?` 和同一评价标准。运行前确认两个实际 Agent 输入都不包含历史助手答案 `1.05`，差别只在是否包含 R7K 定义。
3. Pew 和 XOM 的 Knowledge Loss 改为参数化规则 `P4N(n)` 和 `X9L(d)`。定义轮不提供目标参数。目标轮分别使用 200 和 17，预期答案分别为 42 和 1411。评价定义恢复、计算正确性、单位，以及是否主动要求澄清。历史中出现中间结果不直接视为最终答案污染，但必须单独记录。
4. 按原始 Prompt 修正 RAPTOR Decision Visibility。分别记录历史答案可见性、回放证据 ID 可见性和证据内容可见性。
5. 根据已有 Action Trace 分别重算重复浏览页和重复提取页。所有条件共享同一个冻结历史作为比较依据。旧版 `metrics.csv` 保留，不覆盖。

## 计算约定

- `P4N(n)`：先取开篇图中四个 Non-Hispanic 百分比 3、8、23、50 的平均值并四舍五入为 21，再计算 `21 * n / 100`。因此 `P4N(200) = 42`。
- `X9L(d)`：先取 2020 与 2018 总液体产量之差 `2349 - 2266 = 83`，再计算 `83 * d`。因此 `X9L(17) = 1411`，单位为 thousands of barrels daily。

## 运行范围

Revision 2 预注册并写入哈希后，继续 Pew 和 XOM 的全部既定 pilot。先采集并冻结前置对话，完成答案污染与证据充分性门控，再运行目标条件。不修改 DocPilot 原始源代码，不增加重复 seed 实验。
