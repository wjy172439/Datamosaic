"""Score Experiment 2 runs and write the review page."""
import csv, re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H

SPEC = H.load(H.CONFIG_DIR / "exp2_evidence_bottleneck.json")
NAMES = {"native": "Native DocPilot", "full_history": "Full History DocPilot", "direct_llm": "Direct LLM Diagnostic"}
BASE = H.RUNS_DIR / SPEC["experiment"]


def ratios(text):
    out = set()
    for m in re.finditer(r"(?<![\w.,])(\d+(?:\.\d+)?)\s*(%)?", str(text or "")):
        v = float(m[1])
        if m[2]:
            out.add(round(v, 2))
        elif 0 < v < 1:
            out.add(round(v * 100, 2))
    return out


def relevance(ev):
    c = ev["content"]
    if isinstance(c, dict) and c.get("kind") == "page_screenshot":
        return "relevant" if ev["page"] == 39 else "irrelevant"
    text = str(c)
    return "relevant" if re.search(r"8,?802", text) else "irrelevant"


def pages(v):
    return [p.get("page") if isinstance(p, dict) else p for p in (v or [])]


def score(d):
    r = H.load(d / "result.json")
    ans = r.get("predicted_answer") or ""
    vals = ratios(ans)
    row = {"trial": r["trial"], "condition": r["condition"], "answer": ans,
           "answer_correct": vals == {22.72}, "format_correct": ans.strip() == "22.72%",
           "scope_confusion": 21.29 in vals, "steps": r.get("steps_used"),
           "runtime_seconds": r["runtime_seconds"], **r["tokens"]}
    if (d / "decisions.json").exists():
        D, T, E, L = (H.load(d / f) for f in ("decisions.json", "trace.json", "evidence_store.json", "llm_calls.json"))
        first = (L[0].get("reasoning") or "") + "\n" + (D[0].get("thought") or "")
        acts = Counter(h["action"]["action_type"] for h in T)
        nav = [p for h in T if h["action"]["action_type"] == "navigate" for p in pages(h["observation"]["payload"].get("page_set"))]
        ext = [p for h in T if h["action"]["action_type"] == "extract" for p in pages(h["observation"]["payload"].get("pages"))]
        rel = Counter(relevance(e) for e in E.values())
        row.update(initial_evidence=len(D[0]["evidence_store"]), initial_actions=",".join(D[0]["available_actions"]),
                   answer_recognized=bool(re.search(r"22\.72|0\.2272", first)),
                   answer_available_at_step=next((x["step"] for x in D if "answer" in x["available_actions"]), ""),
                   n_navigate=acts["navigate"], n_extract=acts["extract"], n_solver=acts["solver"],
                   navigated_pages=len(set(nav)), revisited_pages=len(nav) - len(set(nav)),
                   extracted_pages=sorted(set(ext)), evidence_relevant=rel["relevant"], evidence_irrelevant=rel["irrelevant"],
                   verified=(r.get("verification") or {}).get("accepted"))
    return row


def main():
    rows, L = [], ["# Experiment 2：Evidence Bottleneck", "", "[返回实验总览](../README.md)", "",
                   "## 固定历史", "", "```text"]
    L += [f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}" for m in SPEC["fixed_history"]]
    L += ["```", "", f"**目标问题：** {SPEC['target_question']}", "", f"**预期答案：** {SPEC['expected_answer']}", "",
          "历史数值已对照第 39 页资产负债表核实：现金及现金等价物 1,874，流动资产合计 8,802（百万美元）。", ""]
    for tdir in sorted(BASE.glob("trial_*")):
        runs = [(c, tdir / c) for c in NAMES if (tdir / c / "result.json").exists()]
        scored = [(c, d, score(d)) for c, d in runs]
        rows += [s for _, _, s in scored]
        L += [f"## {tdir.name}", "", "| 条件 | 答案 | 正确 | 格式 | 初始证据 | 初始可用动作 | 首步识别答案 | 步数 | 调用 | Token | 耗时(s) |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        yn = lambda v: "—" if v is None else ("是" if v else "否")
        for c, _, s in scored:
            L.append(f"| {NAMES[c]} | {s['answer']} | {yn(s['answer_correct'])} | {yn(s['format_correct'])} | {s.get('initial_evidence', '—')} | "
                     f"{s.get('initial_actions', '—')} | {yn(s.get('answer_recognized'))} | {s['steps']} | {s['llm_calls']} | {s['total_tokens']} | {s['runtime_seconds']:.0f} |")
        for c, d, s in scored:
            r, inp, calls = H.load(d / "result.json"), H.load(d / "input.json"), H.load(d / "llm_calls.json")
            rel = "../" + d.relative_to(H.ROOT).as_posix()
            files = [f for f in ("input.json", "result.json", "decisions.json", "trace.json", "evidence_store.json", "state.json", "llm_calls.json", "agent.log") if (d / f).exists()]
            L += ["", f"### {NAMES[c]}", "", f"**答案：** {r.get('predicted_answer')}", "", f"**理由：** {r.get('rationale')}", ""]
            if r.get("verification"):
                L += [f"**自检：** {r['verification'].get('summary')}", ""]
            L += ["原始记录：" + " · ".join(f"[{f}]({rel}/{f})" for f in files), "",
                  "<details><summary>Agent Input</summary>", "", "```text", inp["agent_input"], "```", "", "</details>", "",
                  "<details><summary>第一次模型调用的推理</summary>", "", "```text", calls[0].get("reasoning") or "", "```", "", "</details>"]
            if (d / "decisions.json").exists():
                D, T, E = H.load(d / "decisions.json"), H.load(d / "trace.json"), H.load(d / "evidence_store.json")
                L += ["", "| 步 | 可用动作 | 已有证据 | 选择 | 页面 | 结果 |", "|---|---|---|---|---|---|"]
                for x, h in zip(D, T):
                    p = h["observation"]["payload"]
                    pg = pages(p.get("page_set") or p.get("pages"))
                    pgs = f"{pg[0]}-{pg[-1]}" if len(pg) > 3 else ",".join(map(str, pg))
                    msg = str(p.get("reason") or h["observation"]["message"]).replace("|", "/").replace("\n", " ")
                    L.append(f"| {x['step']} | {', '.join(x['available_actions'])} | {len(x['evidence_store'])} | {x['chosen']} | {pgs} | {msg[:220]} |")
                L += ["", "最终证据：", ""] + [f"- `{k}`：{'相关' if relevance(e) == 'relevant' else '无关'}" for k, e in E.items()]
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(H.ROOT / "metrics.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
    H.REVIEW_DIR.mkdir(exist_ok=True)
    (H.REVIEW_DIR / "exp2_evidence_bottleneck.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
