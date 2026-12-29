# 已冻结的实验结果

以下目录不再修改。树哈希可用 `git rev-parse HEAD:experiments/<目录>` 核对。

| 阶段 | 目录 | Git 树哈希 |
|---|---|---|
| Stage 0 | [bestbuy_2023_10k](bestbuy_2023_10k/README.md) | `091edddd7541ba17fd90a363025af5522faaf75a` |
| Stage 1 | [stage1_case_study](stage1_case_study/README.md) | `01538d4ed6064c482ba4fb48c9256b649076785d` |

Stage 1 的脚本按服务器上的原始布局编写，放进 `scripts/` 后相对路径失效。为保持冻结，这些脚本原样保留；Stage 1.1 起的脚本已改为按实验根目录定位文件。
