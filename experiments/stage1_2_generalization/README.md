# Stage 1.2：跨文档局限性验证

本阶段把跨轮知识丢失、历史信息充分时仍重新检索、以及历史证据复用问题放到三份新文档上检查。

原预注册见 `config/preregistration.json`，校验值见 `config/preregistration.sha256`，二者保持不变。运行前修订见 `config/preregistration_revision1.json` 和 `config/revision1_notes.md`。

[原 Case 设计](review/cases.md) · [修订后 Case](review/cases_revision1.md) · [PDF 核对](review/pdf_inspection.md) · [RAPTOR pilot](review/raptor_pilot.md)

## 状态

| 项目 | 状态 |
|---|---|
| 原设计与预注册 | 已保留 |
| 运行前修订 1 | 已完成 |
| 脚本与无 API 输入检查 | 已完成 |
| RAPTOR 前置采集与目标 pilot | 已完成，等待审核 |
| Pew | 未运行 |
| XOM | 未运行 |

## 修订要点

- Knowledge Loss 指标名改为 `R7K`、`P4N`、`X9L`。
- 每份文档增加一次短历史 Native 对照，使用前置第 1 至第 4 轮。
- Knowledge Loss 污染检查覆盖全部前置助手回复。
- Evidence Reuse 在证据冻结后、目标运行前，按对话和全部证据内容人工确认。
- 多轮证据汇总检查 ID 冲突、重复记录和来源轮次，并保存回放映射。
- 增加 Definition Recovery、Unnecessary Retrieval、Citation Precision、Decision Visibility。
- 全部文档的目标运行数改为 39。

## RAPTOR pilot

Knowledge Loss 在第 1 轮确认定义时已经算出 `1.05`，该 Case 标为污染，4 次目标运行未执行。Redundant Retrieval 和 Evidence Reuse 共完成 9 次目标运行，答案都正确。

- Full History 在历史答案已经给出 56.6% 后仍重新检索第 8 页。
- Replay 在同一问题上直接回答，没有再次检索。
- 充分历史证据被回放后，Agent 仍先 navigate，但没有再次 extract。
- 历史证据不足时，三个条件都检索了新页面。

## 文件

- `config/`：原预注册、修订预注册、Case、Baseline、校验值。
- `scripts/`：`harness.py`、`check_inputs.py`、`run_stage12.py`、`prepare_gates.py`。
- `review/`：设计页、门控、RAPTOR 审查。
- `metrics.csv`：RAPTOR 目标轮指标。
- `runs/`：前置、冻结证据和目标运行。工作区缓存未上传。
- `runner_logs/`：采集与目标运行日志。

## 复现

```bash
export DASHSCOPE_API_KEY=...
python scripts/check_inputs.py --document raptor
python scripts/run_stage12.py --precursor --document raptor
python scripts/run_stage12.py --freeze --document raptor
python scripts/prepare_gates.py raptor
# 人工写入 review/gates 后再运行
python scripts/run_stage12.py --targets --document raptor
```

已有结果不能覆盖重跑。Pew 和 XOM 在下一步审核前保持锁定。
