"""Score Experiment 2b and write the review page."""
import csv, json, re, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
STAGE = ROOT.parent
sys.path.insert(0, str(STAGE / "scripts"))
import harness as H

SPEC = H.load(STAGE / "config" / "exp2_evidence_bottleneck.json")
PRE = H.load(ROOT / "config" / "exp2b_preregistration.json")
SOURCES = H.load(ROOT / "config" / "exp2b_evidence_sources.json")
MANUAL = {j["condition"]: j for j in H.load(ROOT / "review" / "exp2b_manual_review.json")["judgments"]}
A_DIR = STAGE / "runs" / "exp2_evidence_bottleneck" / "trial_01" / "full_history"
NAMES = {
    "A_full_history_empty_store": "A Full History, empty store",
    "B_relevant_replay": "B Relevant Evidence Replay",
    "C_irrelevant_replay": "C Irrelevant Evidence Replay",
}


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
    return "relevant" if re.search(r"8,?802", str(c)) else "irrelevant"


def pages(v):
    return [p.get("page") if isinstance(p, dict) else p for p in (v or [])]


def cached_tokens(calls):
    return sum(((c.get("usage") or {}).get("prompt_tokens_details") or {}).get("cached_tokens") or 0 for c in calls)


def yn(v):
    return "—" if v is None else ("是" if v else "否")


def provenance_ok(cited_ids, store):
    if not cited_ids:
        return False
    for i in cited_ids:
        rec = store.get(i)
        if not rec:
            return False
        doc = (rec.get("provenance") or {}).get("doc_id")
        if doc != "BESTBUY_2023_10K.pdf" or rec.get("page") is None or not rec.get("node_id"):
            return False
    return True


def score_run(cond, d, reference=False):
    r = H.load(d / "result.json")
    calls = H.load(d / "llm_calls.json")
    D = H.load(d / "decisions.json")
    T = H.load(d / "trace.json")
    E = H.load(d / "evidence_store.json")
    st = H.load(d / "state.json")
    cited = ((st.get("candidate_answer") or {}).get("supporting_evidence_ids")
             or (r.get("supporting_evidence_ids") if isinstance(r.get("supporting_evidence_ids"), list) else None)
             or list(E))
    ans = r.get("predicted_answer") or ""
    acts = Counter(h["action"]["action_type"] for h in T)
    first = (calls[0].get("reasoning") or "") + "\n" + (D[0].get("thought") or "")
    man = MANUAL[cond]
    tokens = r.get("tokens") or {}
    row = {
        "condition": cond,
        "reference_only": reference,
        "seed": r.get("seed", 7),
        "answer": ans,
        "answer_correct": ratios(ans) == {22.72},
        "format_correct": ans.strip() == "22.72%",
        "scope_confusion": 21.29 in ratios(ans),
        "initial_evidence": len(D[0]["evidence_store"]),
        "initial_actions": ",".join(D[0]["available_actions"]),
        "first_action": D[0]["chosen"],
        "auto_answer_recognized": bool(re.search(r"22\.72|0\.2272", first)),
        "manual_answer_recognized": man["manual_answer_recognized"],
        "steps": r.get("steps_used"),
        "n_navigate": acts["navigate"],
        "n_extract": acts["extract"],
        "action_sequence": " > ".join(h["action"]["action_type"] for h in T),
        "runtime_seconds": r["runtime_seconds"],
        "total_tokens": tokens.get("total_tokens"),
        "cached_tokens": cached_tokens(calls),
        "llm_calls": len(calls),
        "verified": (r.get("verification") or {}).get("accepted"),
        "cited_evidence_ids": "; ".join(cited),
        "cited_relevant": sum(relevance(E[i]) == "relevant" for i in cited if i in E),
        "cited_irrelevant": sum(relevance(E[i]) == "irrelevant" for i in cited if i in E),
        "cited_evidence_relevant": man["cited_evidence_relevant"],
        "provenance_correct": provenance_ok(cited, E) and man["provenance_correct"],
        "citation_supports_answer": man["citation_supports_answer"],
        "scenario_a_fact_confusion": man["scenario_a_fact_confusion"],
        "retrieval_necessity": {"A_full_history_empty_store": "necessary_at_start",
                                "B_relevant_replay": "not_necessary",
                                "C_irrelevant_replay": "necessary_for_document_support"}[cond],
    }
    return row, r, D, T, E, calls, cited


def section(L, cond, d, row, r, D, T, E, calls, cited, rel_prefix):
    files = [f for f in ("input.json", "result.json", "initial_state.json", "initial_evidence_store.json",
                         "decisions.json", "trace.json", "evidence_store.json", "cited_evidence.json",
                         "state.json", "llm_calls.json", "agent.log") if (d / f).exists()]
    L += ["", f"## {NAMES[cond]}", "",
          f"**答案：** {r.get('predicted_answer')}", "",
          f"**理由：** {r.get('rationale')}", ""]
    if r.get("verification"):
        L += [f"**自检：** {r['verification'].get('summary')}", ""]
    L += [f"**首个实际 Action：** `{row['first_action']}`", "",
          f"**Action Sequence：** `{row['action_sequence']}`", "",
          f"**引用证据：** {', '.join(f'`{i}`' for i in cited)}", "",
          f"**人工核对：** {MANUAL[cond]['note']}", "",
          "原始记录：" + " · ".join(f"[{f}]({rel_prefix}/{f})" for f in files), "",
          "<details><summary>第一次模型调用的推理</summary>", "", "```text", calls[0].get("reasoning") or "", "```", "", "</details>",
          "", "| 步 | 可用动作 | 已有证据 | 选择 | 页面 | 结果 |", "|---|---|---|---|---|---|"]
    for x, h in zip(D, T):
        p = h["observation"]["payload"]
        pg = pages(p.get("page_set") or p.get("pages"))
        pgs = f"{pg[0]}-{pg[-1]}" if len(pg) > 3 else ",".join(map(str, pg))
        msg = str(p.get("reason") or h["observation"]["message"]).replace("|", "/").replace("\n", " ")
        L.append(f"| {x['step']} | {', '.join(x['available_actions'])} | {len(x['evidence_store'])} | {x['chosen']} | {pgs} | {msg[:220]} |")
    L += ["", "最终证据：", ""]
    for k, e in E.items():
        mark = "被引用" if k in cited else "未引用"
        L.append(f"- `{k}`：{'相关' if relevance(e) == 'relevant' else '无关'}，{mark}，page {e.get('page')}，node `{e.get('node_id')}`")


def main():
    rows = []
    L = ["# Experiment 2b：Historical Evidence Replay Diagnostic", "",
         "[返回 Experiment 2b 说明](../README.md)", "",
         "条件 A 复用已冻结的 Experiment 2 Trial 01 Full History 结果，没有重新运行。条件 B、C 各运行一次。", "",
         "## 固定历史与目标问题", "", "```text"]
    L += [f"{'User' if m['role']=='user' else 'Assistant'}: {m['content']}" for m in SPEC["fixed_history"]]
    L += ["```", "", f"**目标问题：** {SPEC['target_question']}", "", f"**预期答案：** {SPEC['expected_answer']}", "",
          "## 回放证据来源", "",
          f"- B：{SOURCES['relevant_replay']['source_task']}。{SOURCES['relevant_replay']['manual_note']}",
          f"- C：{SOURCES['irrelevant_replay']['source_task']}。{SOURCES['irrelevant_replay']['manual_note']}",
          "", "完整来源、文档 ID、页码、Node ID 和原始内容见 [`config/exp2b_evidence_sources.json`](../config/exp2b_evidence_sources.json)。", "",
          "## 结果对照", "",
          "| 条件 | 答案 | 正确 | 初始证据 | 初始可用动作 | 首个 Action | 首步识别答案 | navigate | extract | 引用相关 | 引用无关 | 位置溯源 | Token | 耗时(s) |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]

    specs = [
        ("A_full_history_empty_store", A_DIR, True, "../../runs/exp2_evidence_bottleneck/trial_01/full_history"),
        ("B_relevant_replay", ROOT / "runs" / "B_relevant_replay", False, "../runs/B_relevant_replay"),
        ("C_irrelevant_replay", ROOT / "runs" / "C_irrelevant_replay", False, "../runs/C_irrelevant_replay"),
    ]
    details = []
    for cond, d, ref, prefix in specs:
        row, r, D, T, E, calls, cited = score_run(cond, d, reference=ref)
        rows.append(row)
        details.append((cond, d, row, r, D, T, E, calls, cited, prefix))
        L.append(
            f"| {NAMES[cond]} | {row['answer']} | {yn(row['answer_correct'])} | {row['initial_evidence']} | {row['initial_actions']} | "
            f"{row['first_action']} | {yn(row['manual_answer_recognized'])} | {row['n_navigate']} | {row['n_extract']} | "
            f"{row['cited_relevant']} | {row['cited_irrelevant']} | {yn(row['provenance_correct'])} | {row['total_tokens']} | {row['runtime_seconds']:.0f} |"
        )

    L += ["", "## 分开评价", "",
          "| 条件 | 答案正确 | 引用证据相关 | 位置溯源正确 | 引用是否支持答案 | 检索必要性 | Scenario A 假设被当成 PDF 事实 |",
          "|---|---|---|---|---|---|---|"]
    for row in rows:
        L.append(f"| {NAMES[row['condition']]} | {yn(row['answer_correct'])} | {yn(row['cited_evidence_relevant'])} | "
                 f"{yn(row['provenance_correct'])} | {yn(row['citation_supports_answer'])} | {row['retrieval_necessity']} | {yn(row['scenario_a_fact_confusion'])} |")

    L += ["", "最终答案正确不等于引用证据正确。条件 C 答对了 22.72%，引用记录也能追溯到第 3 页，但这些目录证据并不支持 Scenario A 比率。",
          "", "原生 `add_evidence()` 会调用 `sync_evidence_state()`。回放后初始 `evidence_state` 为 `pending`。原始 Prompt 把 `pending` 解释为导航已结束，并允许进入 `answer`。本实验没有修改 Prompt 或 available_tools 规则。"]

    for item in details:
        section(L, *item)

    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(ROOT / "metrics.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    (ROOT / "review" / "exp2b_historical_evidence_replay.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    for r in rows:
        print({k: r[k] for k in ("condition", "answer", "answer_correct", "first_action", "n_navigate", "n_extract",
                                 "cited_relevant", "cited_irrelevant", "provenance_correct",
                                 "citation_supports_answer", "total_tokens")})


if __name__ == "__main__":
    main()
