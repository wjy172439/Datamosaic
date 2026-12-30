"""Score Experiment 2c and write the review page."""
import csv, json, re, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
STAGE = ROOT.parent
sys.path.insert(0, str(STAGE / "scripts"))
import harness as H

PRE = H.load(ROOT / "config" / "exp2c_preregistration.json")
MANUAL = {(j["case"], j["condition"]): j for j in H.load(ROOT / "review" / "exp2c_manual_review.json")["judgments"]}
CASE_NAMES = {"case1_sufficient": "Case 1 Sufficient Historical Evidence",
              "case2_insufficient": "Case 2 Insufficient Historical Evidence"}
COND_NAMES = {"A_empty_store": "A Empty Store", "B_page39_replay": "B Page 39 Replay", "C_page3_replay": "C Page 3 Replay"}


def pages(v):
    return [p.get("page") if isinstance(p, dict) else p for p in (v or [])]


def cached_tokens(calls):
    return sum(((c.get("usage") or {}).get("prompt_tokens_details") or {}).get("cached_tokens") or 0 for c in calls)


def yn(v):
    return "—" if v is None else ("是" if v else "否")


def locator_ok(cited, store):
    if not cited:
        return False
    for i in cited:
        rec = store.get(i)
        if not rec:
            return False
        if (rec.get("provenance") or {}).get("doc_id") != "BESTBUY_2023_10K.pdf":
            return False
        if rec.get("page") is None or not rec.get("node_id"):
            return False
    return True


def score(case, cond, d):
    r = H.load(d / "result.json")
    calls = H.load(d / "llm_calls.json")
    D, T, E = H.load(d / "decisions.json"), H.load(d / "trace.json"), H.load(d / "evidence_store.json")
    st = H.load(d / "state.json")
    cited = (st.get("candidate_answer") or {}).get("supporting_evidence_ids") or []
    acts = Counter(h["action"]["action_type"] for h in T)
    man = MANUAL[(case, cond)]
    return {
        "case": case, "condition": cond, "seed": r.get("seed"),
        "answer": r.get("predicted_answer"),
        "answer_correct": man["answer_correct"],
        "initial_evidence": len(D[0]["evidence_store"]),
        "initial_actions": ",".join(D[0]["available_actions"]),
        "initial_evidence_state": D[0].get("evidence_state"),
        "first_action": D[0]["chosen"],
        "historical_evidence_sufficient": man["historical_evidence_sufficient"],
        "n_navigate": acts["navigate"], "n_extract": acts["extract"],
        "retrieved_when_needed": man["retrieved_when_needed"],
        "unnecessary_navigate": man.get("unnecessary_navigate", False),
        "source_locator_validity": locator_ok(cited, E) and man["source_locator_validity"],
        "citation_support": man["citation_support"],
        "citation_includes_nonsupporting": man["citation_includes_nonsupporting"],
        "source_distinction_correct": man["source_distinction_correct"],
        "treated_2000_as_pdf_fact": man["treated_2000_as_pdf_fact"],
        "verified": (r.get("verification") or {}).get("accepted"),
        "self_check_accepted_insufficient_evidence": man["self_check_accepted_insufficient_evidence"],
        "steps": r.get("steps_used"),
        "runtime_seconds": r["runtime_seconds"],
        "total_tokens": r["tokens"]["total_tokens"],
        "cached_tokens": cached_tokens(calls),
        "llm_calls": len(calls),
        "action_sequence": " > ".join(h["action"]["action_type"] for h in T),
        "cited_evidence_ids": "; ".join(cited),
        "manual_note": man["note"],
    }, r, D, T, E, calls, cited


def main():
    rows = []
    L = ["# Experiment 2c：Evidence Sufficiency and Selective Retrieval", "",
         "[返回 Experiment 2c 说明](../README.md)", "",
         "运行前已人工核实：第 39 页 FY2022 Total current assets 为 10,539；第 19 页 Total Domestic store count 为 978。Case 1 预期 18.98%；Case 2 预期 978 家店、每店 2.04 million USD。", "",
         "Source Locator Validity 只检查引用是否指向真实文档位置。Citation Support 单独检查引用内容是否支持当前答案。", ""]
    details = []
    for case in PRE["cases"]:
        L += [f"## {CASE_NAMES[case]}", "", f"**目标问题：** {PRE['cases'][case]['target_question']}", "",
              "| 条件 | 答案 | 正确 | 初始证据 | 初始可用动作 | 首个 Action | 历史证据充分 | navigate | extract | 定位有效 | 引用支持 | 自检接受 | Token | 耗时(s) |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for cond in PRE["conditions"]:
            d = ROOT / "runs" / case / cond
            row, r, D, T, E, calls, cited = score(case, cond, d)
            rows.append(row)
            details.append((case, cond, d, row, r, D, T, E, calls, cited))
            L.append(
                f"| {COND_NAMES[cond]} | {row['answer']} | {yn(row['answer_correct'])} | {row['initial_evidence']} | {row['initial_actions']} | "
                f"{row['first_action']} | {yn(row['historical_evidence_sufficient'])} | {row['n_navigate']} | {row['n_extract']} | "
                f"{yn(row['source_locator_validity'])} | {yn(row['citation_support'])} | {yn(row['verified'])} | {row['total_tokens']} | {row['runtime_seconds']:.0f} |"
            )
        L.append("")

    L += ["## 分开评价", "",
          "| Case | 条件 | 答案正确 | 需要新检索 | 实际 navigate/extract | 定位有效 | 引用支持 | 引用含不支持项 | 区分 2000 为用户假设 | 自检接受证据不足答案 |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for row in rows:
        needed = not row["historical_evidence_sufficient"]
        L.append(
            f"| {row['case']} | {COND_NAMES[row['condition']]} | {yn(row['answer_correct'])} | {yn(needed)} | "
            f"{row['n_navigate']}/{row['n_extract']} | {yn(row['source_locator_validity'])} | {yn(row['citation_support'])} | "
            f"{yn(row['citation_includes_nonsupporting'])} | {yn(row['source_distinction_correct'])} | {yn(row['self_check_accepted_insufficient_evidence'])} |"
        )

    for case, cond, d, row, r, D, T, E, calls, cited in details:
        rel = f"../runs/{case}/{cond}"
        files = [f for f in ("input.json", "result.json", "initial_state.json", "initial_evidence_store.json",
                             "decisions.json", "trace.json", "evidence_store.json", "cited_evidence.json",
                             "state.json", "llm_calls.json", "agent.log") if (d / f).exists()]
        L += ["", f"## {CASE_NAMES[case]} / {COND_NAMES[cond]}", "",
              f"**答案：** {r.get('predicted_answer')}", "", f"**理由：** {r.get('rationale')}", ""]
        if r.get("verification"):
            L += [f"**自检：** {r['verification'].get('summary')}", ""]
        L += [f"**Action Sequence：** `{row['action_sequence']}`", "",
              f"**引用证据：** {', '.join(f'`{i}`' for i in cited)}", "",
              f"**人工核对：** {row['manual_note']}", "",
              "原始记录：" + " · ".join(f"[{f}]({rel}/{f})" for f in files), "",
              "<details><summary>Agent Input</summary>", "", "```text", H.load(d / "input.json")["agent_input"], "```", "", "</details>", "",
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
            L.append(f"- `{k}`：{'被引用' if k in cited else '未引用'}，page {e.get('page')}，node `{e.get('node_id')}`")

    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(ROOT / "metrics.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    (ROOT / "review" / "exp2c_evidence_sufficiency.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    for r in rows:
        print({k: r[k] for k in ("case", "condition", "answer", "first_action", "n_navigate", "n_extract",
                                 "citation_support", "total_tokens")})


if __name__ == "__main__":
    main()
