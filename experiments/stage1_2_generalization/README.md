# Stage 1.2：跨文档局限性验证

本阶段把跨轮知识丢失、历史信息充分时仍重新检索、以及历史证据复用问题放到三份新文档上检查。

原预注册见 `config/preregistration.json`，校验值见 `config/preregistration.sha256`，二者保持不变。Revision 1 见 `config/preregistration_revision1.json`。Revision 2 见 `config/preregistration_revision2.json`。已有 RAPTOR 运行的冻结记录见 `config/freeze_after_raptor_pilot.json`。

[原 Case 设计](review/cases.md) · [Revision 1 Case](review/cases_revision1.md) · [PDF 核对](review/pdf_inspection.md) · [RAPTOR 原 pilot](review/raptor_pilot.md) · [统一对照](review/unified_comparison.md)

## 状态

| 项目 | 状态 |
|---|---|
| 原设计与预注册 | 已冻结 |
| Revision 1 | 已冻结 |
| RAPTOR 原 pilot | 已冻结 |
| Revision 2 | 已完成 |
| RAPTOR Native-only Knowledge Loss 诊断 | 已完成，等待审核 |
| Pew pilot | 已完成，等待审核 |
| XOM pilot | 已完成，等待审核 |

## Revision 2 要点

- 保留 RAPTOR Knowledge Loss 污染判定和 4 次跳过记录。
- 新增 RAPTOR Native Short 与 Native Long 两次诊断运行。
- Pew 与 XOM 的 Knowledge Loss 改为 `P4N(n)` 和 `X9L(d)`。
- 按原始 Prompt 分别记录历史答案、回放证据 ID 和证据内容的可见性。
- 按 Action Trace 分别重算重复浏览页和重复提取页。旧版 `metrics.csv` 保留。

## 文件

- `config/`：原预注册、Revision 1、Revision 2、冻结记录、Case、Baseline、校验值。
- `scripts/`：运行、输入检查、门控材料和 Revision 2 重算脚本。
- `review/`：设计页、门控、分文档审查和统一对照。
- `metrics.csv`：RAPTOR 原 pilot 指标。
- `metrics_revision2.csv`：Revision 2 重算与 Pew、XOM 指标。
- `runs/`：前置、冻结证据、目标运行和失败记录。工作区缓存未上传。
- `runner_logs/`：采集与目标运行日志。

## 复现

```bash
export DASHSCOPE_API_KEY=...
python scripts/check_inputs.py --document all
python scripts/run_stage12.py --native-kl-diagnosis --document raptor
python scripts/run_stage12.py --precursor --document pew
python scripts/run_stage12.py --freeze --document pew
python scripts/prepare_gates.py pew
# 人工写入 review/gates 后再运行
python scripts/run_stage12.py --targets --document pew
```

已有冻结结果不能覆盖重跑。本次结果等待审核。
