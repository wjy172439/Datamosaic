"""Score Experiment 2 runs and write the three-trial review page.

The frozen Trial 01 review page review/exp2_evidence_bottleneck.md is left unchanged.
"""
import csv, json, re, statistics, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H

SPEC = H.load(H.CONFIG_DIR / "exp2_evidence_bottleneck.json")
PROTOCOL = H.load(H.CONFIG_DIR / "exp2_repeat_protocol.json")
MANUAL = {(j["trial"], j["condition"]): j for j in H.load(H.REVIEW_DIR / "exp2_manual_first_step.json")["judgments"]}
NAMES = {"native": "Native DocPilot", "full_history": "Full History DocPilot", "direct_llm": "Direct LLM Diagnostic"}
SEEDS = {int(k): v["seed"] for k, v in PROTOCOL["trials"].items()}
BASE = H.RUNS_DIR / SPEC["experiment"]
NECESSITY = {
    "native": "necessary",
    "full_history": "not_necessary",
    "direct_llm": "not_applicable",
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
    text = str(c)
    return "relevant" if re.search(r"8,?802", text) else "irrelevant"


def pages(v):
    return [p.get("page") if isinstance(p, dict) else p for p in (v or [])]


def cached_tokens(calls):
    return sum(((c.get("usage") or {}).get("prompt_tokens_details") or {}).get("cached_tokens") or 0
               for c in calls)


def yn(v):
    return "—" if v is None else ("是" if v else "否")


def score(d):
    r = H.load(d / "result.json")
    calls = H.load(d / "llm_calls.json")
    ans = r.get("predicted_answer") or ""
    vals = ratios(ans)
    trial, cond = r["trial"], r["condition"]
    man = MANUAL[(trial, cond)]
    row = {
        "trial": trial, "condition": cond, "seed": r.get("seed", SEEDS[trial]),
        "answer": ans, "answer_correct": vals == {22.72}, "format_correct": ans.strip() == "22.72%",
        "scope_confusion": 21.29 in vals, "steps": r.get("steps_used"),
        "runtime_seconds": r["runtime_seconds"],
        "prompt_tokens": r["tokens"]["prompt_tokens"],
        "completion_tokens": r["tokens"]["completion_tokens"],
        "total_tokens": r["tokens"]["total_tokens"],
        "reasoning_tokens": r["tokens"]["reasoning_tokens"],
        "cached_tokens": cached_tokens(calls),
        "llm_calls": len(calls),
        "failed_calls": sum("error" in c for c in calls),
        "retrieval_necessity": NECESSITY[cond],
        "manual_answer_recognized": man["manual_answer_recognized"],
        "manual_note": man["note"],
        "action_sequence": "",
        "evidence_ids": "",
    }
    first = calls[0].get("reasoning") or ""
    if (d / "decisions.json").exists():
        D, T, E = (H.load(d / f) for f in ("decisions.json", "trace.json", "evidence_store.json"))
        first = first + "\n" + (D[0].get("thought") or "")
        acts = Counter(h["action"]["action_type"] for h in T)
        seq = [h["action"]["action_type"] for h in T]
        nav = [p for h in T if h["action"]["action_type"] == "navigate" for p in pages(h["observation"]["payload"].get("page_set"))]
        ext = [p for h in T if h["action"]["action_type"] == "extract" for p in pages(h["observation"]["payload"].get("pages"))]
        rel = Counter(relevance(e) for e in E.values())
        forced = D[0]["evidence_store"] == [] and D[0]["available_actions"] == ["navigate"]
        row.update(
            initial_evidence=len(D[0]["evidence_store"]),
            initial_actions=",".join(D[0]["available_actions"]),
            auto_answer_recognized=bool(re.search(r"22\.72|0\.2272", first)),
            answer_available_at_step=next((x["step"] for x in D if "answer" in x["available_actions"]), ""),
            n_navigate=acts["navigate"], n_extract=acts["extract"], n_solver=acts["solver"],
            navigated_pages=len(set(nav)), revisited_pages=len(nav) - len(set(nav)),
            extracted_pages=sorted(set(ext)),
            evidence_relevant=rel["relevant"], evidence_irrelevant=rel["irrelevant"],
            forced_document_retrieval=forced,
            action_sequence=" > ".join(seq),
            evidence_ids="; ".join(E),
            verified=(r.get("verification") or {}).get("accepted"),
        )
    else:
        row.update(
            initial_evidence="", initial_actions="",
            auto_answer_recognized=bool(re.search(r"22\.72|0\.2272", first)),
            answer_available_at_step="", n_navigate=0, n_extract=0, n_solver=0,
            navigated_pages=0, revisited_pages=0, extracted_pages=[],
            evidence_relevant=0, evidence_irrelevant=0,
            forced_document_retrieval=False, verified="",
        )
    return row


def mean_sd(vals):
    if len(vals) < 2:
        return vals[0], 0.0
    return statistics.mean(vals), statistics.stdev(vals)


def fmt_num(v, digits=1):
    if isinstance(v, float):
        return f"{v:.{digits}f}"
    return str(v)


def main():
    rows, L = [], [
        "# Experiment 2：Evidence Bottleneck（三次独立试验）",
        "",
        "[返回实验总览](../README.md) · [Trial 01 原始审查页](exp2_evidence_bottleneck.md) · [重复实验协议](../config/exp2_repeat_protocol.json)",
        "",
        "Trial 01 的原始结果和审查页保持冻结。本页汇总 Trial 01–03。评价把 Evidence Relevance 和 Retrieval Necessity 分开：重新取得的相关证据仍记为相关。",
        "",
        "## 固定历史", "", "```text",
    ]
    L += [f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}" for m in SPEC["fixed_history"]]
    L += ["```", "", f"**目标问题：** {SPEC['target_question']}", "", f"**预期答案：** {SPEC['expected_answer']}", "",
          "历史数值已对照第 39 页资产负债表核实：现金及现金等价物 1,874，流动资产合计 8,802（百万美元）。", "",
          "## 三次试验汇总", "",
          "| 条件 | 正确率 | Total Tokens 均值 | 标准差 | Cached Tokens 均值 | 标准差 | 调用均值 | 标准差 | 耗时均值(s) | 标准差 | 首步识别（人工） | 强制文档检索 |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]

    scored_all = []
    for tdir in sorted(BASE.glob("trial_*")):
        for c in NAMES:
            d = tdir / c
            if (d / "result.json").exists():
                scored_all.append((c, d, score(d)))
                rows.append(scored_all[-1][2])

    for cond in NAMES:
        items = [s for c, _, s in scored_all if c == cond]
        acc = sum(s["answer_correct"] for s in items)
        tok_m, tok_s = mean_sd([s["total_tokens"] for s in items])
        cac_m, cac_s = mean_sd([s["cached_tokens"] for s in items])
        cal_m, cal_s = mean_sd([s["llm_calls"] for s in items])
        tim_m, tim_s = mean_sd([s["runtime_seconds"] for s in items])
        rec = sum(bool(s["manual_answer_recognized"]) for s in items)
        forced = sum(bool(s.get("forced_document_retrieval")) for s in items)
        L.append(
            f"| {NAMES[cond]} | {acc}/{len(items)} | {tok_m:.0f} | {tok_s:.0f} | {cac_m:.0f} | {cac_s:.0f} | "
            f"{cal_m:.1f} | {cal_s:.1f} | {tim_m:.1f} | {tim_s:.1f} | {rec}/{len(items)} | {forced}/{len(items)} |"
        )

    L += ["", "标准差为样本标准差（n−1）。强制文档检索指 DocPilot 首步 Evidence Store 为空且唯一可用动作是 `navigate`。Direct LLM 不做文档检索。", ""]

    L += ["## 首步答案识别（人工核对）", "",
          "自动规则只检查首步推理是否出现 22.72%。人工核对要求模型把该数值识别为当前问题的答案。", "",
          "| Trial | 条件 | 自动出现 22.72% | 人工识别当前答案 | 核对说明 |",
          "|---|---|---|---|---|"]
    for c, _, s in scored_all:
        L.append(f"| {s['trial']} | {NAMES[c]} | {yn(s.get('auto_answer_recognized'))} | {yn(s['manual_answer_recognized'])} | {s['manual_note']} |")

    L += ["", "## Evidence Relevance 与 Retrieval Necessity", "",
          "| Trial | 条件 | Retrieval Necessity | 相关证据 | 无关证据 | 说明 |",
          "|---|---|---|---|---|---|"]
    notes = {
        "necessary": "输入中没有历史答案，需要检索文档才能计算。",
        "not_necessary": "输入已含已核实的 Scenario A 答案。重新取得的第 39 页证据仍记为相关。",
        "not_applicable": "该条件不检索文档。",
    }
    for c, _, s in scored_all:
        L.append(f"| {s['trial']} | {NAMES[c]} | {s['retrieval_necessity']} | {s.get('evidence_relevant', '—')} | "
                 f"{s.get('evidence_irrelevant', '—')} | {notes[s['retrieval_necessity']]} |")

    for tdir in sorted(BASE.glob("trial_*")):
        scored = [(c, d, s) for c, d, s in scored_all if d.parent == tdir]
        if not scored:
            continue
        seed = SEEDS[scored[0][2]["trial"]]
        L += ["", f"## {tdir.name}（seed {seed}）", "",
              "| 条件 | 答案 | 正确 | 格式 | 首步识别（人工） | 强制检索 | 步数 | 调用 | Total Tokens | Cached Tokens | 耗时(s) |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for c, _, s in scored:
            L.append(f"| {NAMES[c]} | {s['answer']} | {yn(s['answer_correct'])} | {yn(s['format_correct'])} | "
                     f"{yn(s['manual_answer_recognized'])} | {yn(s.get('forced_document_retrieval'))} | {s['steps']} | "
                     f"{s['llm_calls']} | {s['total_tokens']} | {s['cached_tokens']} | {s['runtime_seconds']:.0f} |")
        for c, d, s in scored:
            r, inp, calls = H.load(d / "result.json"), H.load(d / "input.json"), H.load(d / "llm_calls.json")
            rel = "../" + d.relative_to(H.ROOT).as_posix()
            files = [f for f in ("input.json", "result.json", "decisions.json", "trace.json", "evidence_store.json",
                                 "state.json", "llm_calls.json", "agent.log") if (d / f).exists()]
            L += ["", f"### {NAMES[c]}", "", f"**答案：** {r.get('predicted_answer')}", "", f"**理由：** {r.get('rationale')}", ""]
            if r.get("verification"):
                L += [f"**自检：** {r['verification'].get('summary')}", ""]
            if s.get("action_sequence"):
                L += [f"**Action Sequence：** `{s['action_sequence']}`", ""]
            L += [f"**Retrieval Necessity：** {s['retrieval_necessity']}", ""]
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
                L += ["", "最终证据：", ""] + [
                    f"- `{k}`：{'相关' if relevance(e) == 'relevant' else '无关'}（Retrieval Necessity = {s['retrieval_necessity']}）"
                    for k, e in E.items()
                ]

    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(H.ROOT / "metrics.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    H.REVIEW_DIR.mkdir(exist_ok=True)
    (H.REVIEW_DIR / "exp2_three_trials.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    summary = {
        "n_runs": len(rows),
        "accuracy": {cond: f"{sum(s['answer_correct'] for s in rows if s['condition']==cond)}/3" for cond in NAMES},
    }
    print(json.dumps(summary, ensure_ascii=False))
    for r in rows:
        print({k: r[k] for k in ("trial", "condition", "seed", "answer", "total_tokens", "cached_tokens",
                                 "llm_calls", "runtime_seconds", "manual_answer_recognized",
                                 "forced_document_retrieval", "evidence_relevant", "evidence_irrelevant")})


if __name__ == "__main__":
    main()
