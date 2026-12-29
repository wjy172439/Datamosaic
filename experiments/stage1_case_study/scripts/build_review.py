"""Build one readable review page per case from the recorded conversations."""
import csv, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "review"
OUT.mkdir(exist_ok=True)
CONDS = {"independent": "Independent QA", "native": "Native DocPilot", "full_history": "Full History"}
M = {(r["case"], r["condition"], int(r["round"])): r for r in csv.DictReader(open(HERE / "metrics.csv", encoding="utf-8-sig"))}
cases = json.loads((HERE / "cases.json").read_text())

def cell(x, n=80):
    s = str(x if x not in (None, "") else "（无）").replace("|", "/").replace("\n", " ")
    return s if len(s) <= n else s[:n] + "…"

for cid, case in cases.items():
    conv = {c: json.loads((HERE / f"runs/conversations/{cid}.{c}.json").read_text())["turns"] for c in CONDS}
    L = [f"# {cid}：{case['name']}", "", "[返回实验报告](../README.md)", "", "## 总览", "",
         "| 轮次 | 问题 | 预期 | " + " | ".join(CONDS.values()) + " |", "|---|---|---|---|---|---|"]
    for i, t in enumerate(case["turns"], 1):
        cells = []
        for c in CONDS:
            m = M[(cid, c, i)]
            cells.append(("✓ " if m["reviewed_correct"] == "True" else "✗ ") + cell(m["answer"], 50))
        L.append(f"| {i}{' ★' if t['target'] else ''} | {cell(t['question'], 120)} | {t['expected']} | " + " | ".join(cells) + " |")
    L += ["", "★ 表示目标轮次。"]
    for i, t in enumerate(case["turns"], 1):
        L += ["", f"## 第 {i} 轮{'（目标）' if t['target'] else ''}", "", f"**问题：** {t['question']}", "", f"**预期：** {t['expected']}"]
        for c, name in CONDS.items():
            r, m = conv[c][i - 1], M[(cid, c, i)]
            d = f"../runs/executions/{r['execution']}"
            trace = json.loads((HERE / f"runs/executions/{r['execution']}/trace.json").read_text())
            ev = json.loads((HERE / f"runs/executions/{r['execution']}/evidence_store.json").read_text())
            L += ["", f"### {name}：{'✓ 正确' if m['reviewed_correct'] == 'True' else '✗ 错误'}", "",
                  f"**答案：** {r['answer'] or '（无）'}", "", f"**理由：** {r['rationale'] or '（无）'}", ""]
            if m["note"]:
                L += [f"**备注：** {m['note']}", ""]
            L += [f"- 步数 {m['steps']}，token {m['total_tokens']}，耗时 {float(m['runtime_seconds']):.0f} 秒，自检通过：{m['verified'] or '无'}",
                  f"- 浏览页面 {m['navigated_pages']}（重复 {m['repeat_navigated_pages']}），提取页面 {m['extracted_pages']}（重复 {m['repeat_extracted_pages']}），证据 {m['evidence_count']} 条（与此前轮次相同的节点 {m['repeat_evidence_nodes']}）",
                  f"- 原始记录：[日志]({d}/agent.log) · [Trace]({d}/trace.json) · [Evidence Store]({d}/evidence_store.json) · [State]({d}/state.json) · [模型调用]({d}/llm_calls.json)",
                  "", "<details><summary>实际传入 Agent 的输入</summary>", "", "```text", r["agent_input"], "```", "", "</details>",
                  "", "<details><summary>执行过程与证据</summary>", ""]
            for k, h in enumerate(trace, 1):
                a, o = h["action"], h["observation"]
                p = o.get("payload") or {}
                pages = p.get("page_set") or p.get("pages") or a.get("args", {}).get("pages") or ""
                if isinstance(pages, list):
                    pages = ",".join(str(x.get("page") if isinstance(x, dict) else x) for x in pages)
                L.append(f"{k}. **{a['action_type']}** {pages} — {cell(p.get('reason') or o.get('message'), 300)}")
            L += ["", "证据：", ""] + [f"- `{e}`" for e in ev] + ["", "</details>"]
    (OUT / f"{cid}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
