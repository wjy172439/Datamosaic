# DocPilot 测试：BESTBUY_2023_10K

使用 `module/DocPilot` 的命令行入口，由 `qwen3.7-plus`（阿里云 DashScope）驱动 DocPilot Agent，回答 [`qa.jsonl`](../../examples/analyze/MMLongBench-Doc/BESTBUY_2023_10K/qa.jsonl) 中的 17 道题。

## 结果

17 题中 14 题内容正确，2 题错误，1 题未作答。核对结论为人工判断，未使用 MMLongBench-Doc 官方评分脚本。点击题号可查看该题日志。

| 题号 | 标准答案 | DocPilot 答案 | 核对 | 标注证据页 | 实际证据页 | 步数 |
| --- | --- | --- | --- | --- | --- | --- |
| [1061](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T082155Z-1061.log) | 1.08% | 0.10% | 错误 | [40] | [25] | 9 |
| [1062](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T092232Z-1062.log) | Operations activities | Operating activities | 一致（写法不同） | [42] | [29] | 8 |
| [1063](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T092232Z-1063.log) | 0.263 | 0.263 | 一致 | [25, 39] | [39, 40] | 11 |
| [1064](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T092232Z-1064.log) | 0.488 | 0.488 | 一致 | [39, 40] | [39, 40] | 13 |
| [1065](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T092232Z-1065.log) | 2.91% | 2.911% | 基本一致 | [39, 40] | [39, 40] | 8 |
| [1066](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T092445Z-1066.log) | 29.6% | 29.6% | 一致 | [39] | [30, 39] | 10 |
| [1067](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T092511Z-1067.log) | 1874 | 1,874 | 一致（写法不同） | [44] | [29] | 8 |
| [1068](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T092643Z-1068.log) | the lower of cost or net realizable value | Best Buy records merchandise inventories at the lo… | 包含标准答案 | [45] | [3, 36, 44, 45] | 13 |
| [1069](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T092738Z-1069.log) | 1383 | $1,383 million | 一致（写法不同） | [39] | [32] | 6 |
| [1070](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T092811Z-1070.log) | 0.627 | 0.627 | 一致 | [39, 40] | [39, 40] | 11 |
| [1071](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T092820Z-1071.log) | 25% | 25% | 一致 | [7] | [7] | 5 |
| [1072](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T092938Z-1072.log) | 978 | 978 | 一致 | [19] | [5, 19] | 7 |
| [1073](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T092944Z-1073.log) | 8802 | 8,802 | 一致（写法不同） | [39] | [39] | 9 |
| [1074](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T093152Z-1074.log) | 6.31 | 6.31 | 一致 | [40] | [40] | 8 |
| [1075](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T093153Z-1075.log) | 51.286 | （无） | 未作答 | [40] | [] | 32 |
| [1076](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T093224Z-1076.log) | 20.7% | 20.7% | 一致 | [40] | [60] | 6 |
| [1077](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/20261229T093400Z-1077.log) | 13929 | 2097 | 错误 | [40] | [23, 39] | 18 |

## 文件说明

- [`runs/outputs/qwen3.7-plus/mmlongbench-doc/bestbuy_trace.html`](runs/outputs/qwen3.7-plus/mmlongbench-doc/bestbuy_trace.html)：溯源报告，含执行过程、证据页截图和红框、计算代码。下载后用浏览器打开。
- [`runs/outputs/qwen3.7-plus/mmlongbench-doc/bestbuy_summary.csv`](runs/outputs/qwen3.7-plus/mmlongbench-doc/bestbuy_summary.csv)：逐题结果汇总。
- [`runs/outputs/qwen3.7-plus/mmlongbench-doc/20261229T094904Z-qa.json`](runs/outputs/qwen3.7-plus/mmlongbench-doc/20261229T094904Z-qa.json)：DocPilot 输出的 17 题汇总。`20261229T082639Z-qa.json` 是第 1 题的试跑汇总。
- [`runs/outputs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/`](runs/outputs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/)：每题单独的结果。
- [`runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/`](runs/logs/qwen3.7-plus/mmlongbench-doc/bestbuy_2023_10k/)：每题的运行日志 `.log`、执行轨迹 `.history.jsonl` 和完整状态 `.state.json`。证据内容、页码和位置在 `.state.json` 的 `evidence_store` 中。
- `runs/environment/`：MinerU 3.4.5 预处理结果，包括结构化内容和 75 页截图。
- `runs/.workspace/`：运行中生成的缩略图、局部放大图和发送给模型的图片。
- `setup/`：运行配置、脚本和依赖版本。API key 已替换为 `${DASHSCOPE_API_KEY}`。
- `setup_logs/`：安装、模型下载、预处理和批量运行的终端日志。

## 说明

- 日志和状态文件中的路径是运行服务器上的绝对路径。`/data/wangjiayang/docpilot/runs/` 对应本目录下的 `runs/`。
- `runs/.workspace/llm_images/` 原本生成在 `module/DocPilot/runs/.workspace/llm_images/`。
- 答案关联的 `supporting_evidence_ids` 是当时提取到的全部证据。
- `metadata.last_solver` 只保存最后一次计算。
- 预处理目录中指向原 PDF 的符号链接未收录，原 PDF 在 `examples/analyze/MMLongBench-Doc/BESTBUY_2023_10K/`。
