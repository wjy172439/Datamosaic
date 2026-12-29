"""Compute per-turn metrics for Stage 1 conversations."""
import csv, json, re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"


def numbers(text):
    out = []
    for m in re.finditer(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s*(%|percent)?", str(text or "")):
        try:
            out.append((float(m[1].replace(",", "")), bool(m[2])))
        except ValueError:
            pass
    return out


def has_value(text, expected):
    if expected.endswith("%"):
        v = float(expected[:-1])
        return any((pct and abs(x - v) < 0.006) or (not pct and abs(x - v / 100) < 0.00006) for x, pct in numbers(text))
    v = float(expected)
    return any(not pct and abs(x - v) < 1e-6 for x, pct in numbers(text))


def correct(turn):
    a = turn["answer"]
    if not a:
        return False
    if turn["kind"] == "text":
        s = a.lower()
        return "lower of cost" in s and ("net realizable" in s or "market" in s)
    if turn["kind"] == "multi":
        return all(has_value(a, e) for e in turn["expected"].split(";"))
    return has_value(a, turn["expected"])


def pages_of(v):
    out = set()
    for p in v or []:
        p = p.get("page") if isinstance(p, dict) else p
        if isinstance(p, int):
            out.add(p)
    return out


rows = []
for f in sorted((RUNS / "conversations").glob("*.json")):
    conv = json.loads(f.read_text())
    seen_nav, seen_ext, seen_nodes = set(), set(), set()
    for t in conv["turns"]:
        d = RUNS / "executions" / t["execution"]
        trace = json.loads((d / "trace.json").read_text())
        ev = json.loads((d / "evidence_store.json").read_text())
        acts = Counter(h["action"]["action_type"] for h in trace)
        nav, ext = set(), set()
        for h in trace:
            p = h["observation"].get("payload") or {}
            if h["action"]["action_type"] == "navigate":
                nav |= pages_of(p.get("page_set") or p.get("target_pages"))
            if h["action"]["action_type"] == "extract":
                ext |= pages_of(p.get("pages"))
        nodes = {e["node_id"] for e in ev.values()}
        text = f"{t['answer'] or ''} {t['rationale'] or ''}"
        rows.append({
            "case": conv["case"], "condition": conv["condition"], "round": t["round"], "target": t["target"],
            "expected": t["expected"], "answer": t["answer"], "auto_correct": correct(t),
            "history_msgs_passed": len(t["history_passed"]),
            "steps": t["steps"], **{f"n_{act}": acts.get(act, 0) for act in ("navigate", "extract", "focus", "solver", "answer", "analyze")},
            "total_tokens": t["tokens"]["total_tokens"], "prompt_tokens": t["tokens"]["prompt_tokens"],
            "completion_tokens": t["tokens"]["completion_tokens"], "llm_calls": t["tokens"]["llm_calls"],
            "runtime_seconds": t["runtime_seconds"],
            "navigated_pages": len(nav), "repeat_navigated_pages": len(nav & seen_nav),
            "extracted_pages": sorted(ext), "repeat_extracted_pages": sorted(ext & seen_ext),
            "evidence_count": len(ev), "repeat_evidence_nodes": len(nodes & seen_nodes),
            "evidence_pages": sorted({e["page"] for e in ev.values()}),
            "cites_page": bool(re.search(r"\bpages?\s*\d+|\bp\.\s*\d+", text, re.I)),
            "verified": (t.get("verification") or {}).get("accepted"),
            "execution": t["execution"],
        })
        seen_nav |= nav; seen_ext |= ext; seen_nodes |= nodes

with open(HERE / "metrics.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
print(len(rows), "turns")

# Reviewed verdicts: Case 04 never specified a format, so a correctly scoped ratio
# rounded to two decimals is accepted.
for r in rows:
    r["reviewed_correct"] = r["auto_correct"]
    r["note"] = ""
    if r["case"] == "case04" and not r["auto_correct"] and r["answer"] in ("0.21", "0.23"):
        r["reviewed_correct"] = True
        r["note"] = "correct scope; rounded to two decimals"
    if r["case"].startswith("case02") and r["round"] == 1:
        r["note"] = "also computed LQ7 before being asked"
    if r["answer"] in ("2.746", "2,746", "2,654") or "2,746" in str(r["answer"]):
        r["note"] = "goodwill misread from misaligned MinerU table"
with open(HERE / "metrics.csv", "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
