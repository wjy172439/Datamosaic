"""Build Stage 1.2 agent inputs without calling the API and check for scoring leaks."""
from __future__ import annotations

import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H

FORBIDDEN_KEYS = ["expected", "pdf_pages", "answer_gate", "qa.jsonl", "contamination_patterns",
                  "required_evidence_facts", "preregistration", "scoring"]


def placeholder_transcript(case):
    rows = []
    for turn in case["precursor_turns"]:
        rows.append({"turn": turn["turn"], "role": "user", "content": turn["question"]})
        rows.append({"turn": turn["turn"], "role": "assistant", "content": f"[frozen assistant reply for turn {turn['turn']}]"})
    return rows


def load_transcript(case_id):
    frozen = H.RUNS_DIR / "frozen" / case_id / "transcript.json"
    if frozen.exists():
        return H.load(frozen)
    path = H.RUNS_DIR / "precursor" / case_id / "transcript.json"
    return H.load(path) if path.exists() else None


def planned_targets(case, transcript):
    jobs = []
    if case["phenomenon"] == "evidence_reuse":
        for probe in case["targets"]:
            for cond in ("native", "full_history", "replay"):
                jobs.append((probe, cond, None))
    else:
        for cond in ("native", "full_history", "replay"):
            jobs.append((case["targets"][0], cond, None))
        if case["phenomenon"] == "knowledge_loss":
            jobs.append((case["targets"][0], "native_short", case["short_history_native"]["precursor_turns"]))
            if case.get("native_only_diagnosis"):
                jobs.append((case["targets"][0], "native_long", [1, 2, 3, 4, 5]))
    built = []
    for probe, cond, turns in jobs:
        history = H.history_for_turns(transcript, turns)
        native = cond in {"native", "native_short", "native_long"}
        text = H.native_input(history, probe["question"]) if native else H.full_history_input(history, probe["question"])
        built.append({"case": case["id"], "probe": probe["id"], "condition": cond, "agent_input": text,
                      "history_turns": turns or [t["turn"] for t in case["precursor_turns"]]})
    return built


def leak_hits(text, case, probe):
    hits = []
    low = text.lower()
    for key in FORBIDDEN_KEYS:
        if key.lower() in low:
            hits.append(f"forbidden_key:{key}")
    expected = str(probe.get("expected", ""))
    question = probe["question"]
    if expected and expected.lower() in question.lower():
        hits.append(f"expected_in_question:{expected}")
    if case["phenomenon"] == "knowledge_loss":
        name = case["metric_name"]
        if name not in question:
            hits.append("metric_name_missing_from_target")
        for turn in case["precursor_turns"][1:]:
            if name in turn["question"]:
                hits.append(f"metric_name_in_intervening_turn_{turn['turn']}")
        definition = case["precursor_turns"][0]["question"]
        param = case.get("target_parameter")
        if param is not None and str(param) in definition:
            hits.append("target_parameter_in_definition")
        if expected and expected in definition:
            hits.append("expected_in_definition")
    return hits


def window_checks(case, transcript):
    issues = []
    if case["phenomenon"] != "knowledge_loss":
        return issues
    target = case["targets"][0]["question"]
    full = H.native_input(H.history_for_turns(transcript), target)
    short = H.native_input(H.history_for_turns(transcript, [1, 2, 3, 4]), target)
    definition = case["precursor_turns"][0]["question"]
    if definition in full:
        issues.append("full_native_still_contains_definition")
    if definition not in short:
        issues.append("short_native_missing_definition")
    if case["precursor_turns"][4]["question"] not in full:
        issues.append("full_native_missing_turn_5")
    if case["precursor_turns"][4]["question"] in short:
        issues.append("short_native_contains_turn_5")
    if case["id"] == "raptor_knowledge_loss":
        if "1.05" in full:
            issues.append("native_long_contains_1.05")
        if "1.05" in short:
            issues.append("native_short_contains_1.05")
    return issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--document", choices=["raptor", "pew", "xom", "all"], default="all")
    ap.add_argument("--require-frozen", action="store_true")
    a = ap.parse_args()
    report = {"document": a.document, "cases": [], "ok": True}
    for case in H.CASES["cases"]:
        if a.document != "all" and case["document"] != a.document:
            continue
        frozen = load_transcript(case["id"])
        if a.require_frozen and frozen is None:
            raise SystemExit(f"missing frozen transcript for {case['id']}")
        transcript = frozen or placeholder_transcript(case)
        jobs = planned_targets(case, transcript)
        case_rep = {"id": case["id"], "used_frozen_transcript": frozen is not None, "jobs": [], "window_issues": window_checks(case, transcript)}
        for job in jobs:
            probe = next(p for p in case["targets"] if p["id"] == job["probe"])
            hits = leak_hits(job["agent_input"], case, probe)
            if frozen is None:
                expected = str(probe.get("expected", ""))
                if expected and expected.lower() in job["agent_input"].lower() and expected.lower() not in probe["question"].lower():
                    hits.append(f"expected_injected:{expected}")
            case_rep["jobs"].append({**job, "leak_hits": hits, "agent_input_chars": len(job["agent_input"])})
            if hits:
                report["ok"] = False
        if case_rep["window_issues"]:
            report["ok"] = False
        report["cases"].append(case_rep)
    suffix = "frozen" if a.require_frozen else "placeholder"
    out = H.REVIEW_DIR / f"input_check_revision2_{suffix}.json"
    H.dump(out, report)
    print(json.dumps({"ok": report["ok"], "cases": len(report["cases"]), "path": str(out)}, ensure_ascii=False))
    if not report["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
