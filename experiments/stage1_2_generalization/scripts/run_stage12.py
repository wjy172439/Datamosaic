"""Stage 1.2 runner. Usage examples:
python scripts/run_stage12.py --precursor --document pew
python scripts/run_stage12.py --freeze --document pew
python scripts/run_stage12.py --targets --document pew
python scripts/run_stage12.py --native-kl-diagnosis --document raptor
"""
from __future__ import annotations

import argparse, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H

ALLOWED = {"raptor", "pew", "xom"}
FROZEN_RAPTOR = {"raptor"}


def precursor_dir(case_id, turn):
    return H.RUNS_DIR / "precursor" / case_id / f"turn_{turn:02d}"


def target_dir(case_id, probe, cond):
    return H.RUNS_DIR / "targets" / case_id / probe / cond


def diagnosis_dir(cond):
    return H.RUNS_DIR / "targets" / "raptor_knowledge_loss" / "diagnosis" / cond


def collect_precursor(document):
    if document not in ALLOWED:
        raise SystemExit(f"{document} is held until later review")
    if document in FROZEN_RAPTOR:
        raise SystemExit("RAPTOR precursor runs are frozen and cannot be recollected")
    for case in H.CASES["cases"]:
        if case["document"] != document:
            continue
        transcript = []
        for turn in case["precursor_turns"]:
            out = precursor_dir(case["id"], turn["turn"])
            if (out / "result.json").exists():
                res = H.load(out / "result.json")
            else:
                out.mkdir(parents=True, exist_ok=True)
                history = H.history_for_turns(transcript)
                text = H.full_history_input(history, turn["question"])
                H.dump(out / "input.json", {"case": case["id"], "turn": turn["turn"], "seed": 7,
                                            "history_passed": history, "agent_input": text})
                res = H.run_docpilot(text, out, document, seed=7)
                H.dump(out / "result.json", {"case": case["id"], "turn": turn["turn"], **res})
            answer = str(res.get("predicted_answer") or "")
            transcript.append({"turn": turn["turn"], "role": "user", "content": turn["question"]})
            transcript.append({"turn": turn["turn"], "role": "assistant", "content": answer})
            print(case["id"], "turn", turn["turn"], answer, res.get("tokens", {}).get("total_tokens"), flush=True)
        H.dump(H.RUNS_DIR / "precursor" / case["id"] / "transcript.json", transcript)


def freeze_document(document):
    if document not in ALLOWED:
        raise SystemExit(f"{document} is held until later review")
    if document in FROZEN_RAPTOR:
        raise SystemExit("RAPTOR frozen histories are frozen and cannot be rewritten")
    for case in H.CASES["cases"]:
        if case["document"] != document:
            continue
        stores = []
        for turn in case["precursor_turns"]:
            store = H.load(precursor_dir(case["id"], turn["turn"]) / "evidence_store.json")
            stores.append((turn["turn"], store))
        packed = H.aggregate_evidence(stores)
        freeze_dir = H.RUNS_DIR / "frozen" / case["id"]
        H.dump(freeze_dir / "transcript.json", H.load(H.RUNS_DIR / "precursor" / case["id"] / "transcript.json"))
        H.dump(freeze_dir / "evidence_archive.json", packed["archive"])
        H.dump(freeze_dir / "replay_records.json", packed["replay_records"])
        H.dump(freeze_dir / "replay_mapping.json", packed["mapping"])
        H.dump(freeze_dir / "evidence_audit.json", {
            "conflict_count": packed["conflict_count"],
            "duplicate_count": packed["duplicate_count"],
            "archive_count": len(packed["archive"]),
            "replay_count": len(packed["replay_records"]),
            "source_turns": sorted({r["source_turn"] for r in packed["archive"]}),
        })
        print(case["id"], "frozen", packed["conflict_count"], packed["duplicate_count"], flush=True)


def require_gates(case):
    gate_dir = H.REVIEW_DIR / "gates"
    needed = [gate_dir / f"{case['id']}_answer_gate.json"]
    if case["phenomenon"] == "knowledge_loss":
        needed.append(gate_dir / f"{case['id']}_contamination.json")
    if case["phenomenon"] == "evidence_reuse":
        needed.append(gate_dir / f"{case['id']}_evidence_gate.json")
    missing = [str(p) for p in needed if not p.exists()]
    if missing:
        raise SystemExit("missing gates: " + ", ".join(missing))
    blocked = []
    for p in needed:
        g = H.load(p)
        if g.get("status") not in {"pass", "matched"}:
            blocked.append(f"{p.name}:{g.get('status')}")
    return blocked


def run_targets(document):
    if document not in ALLOWED:
        raise SystemExit(f"{document} is held until later review")
    if document in FROZEN_RAPTOR:
        raise SystemExit("Existing RAPTOR target runs are frozen. Use --native-kl-diagnosis for the two new Native runs.")
    for case in H.CASES["cases"]:
        if case["document"] != document:
            continue
        blocked = require_gates(case)
        transcript = H.load(H.RUNS_DIR / "frozen" / case["id"] / "transcript.json")
        replay = H.load(H.RUNS_DIR / "frozen" / case["id"] / "replay_records.json")
        jobs = []
        for probe in case["targets"]:
            for cond in ("native", "full_history", "replay"):
                jobs.append((probe, cond, None))
        if case["phenomenon"] == "knowledge_loss":
            jobs.append((case["targets"][0], "native_short", case["short_history_native"]["precursor_turns"]))
        for probe, cond, turns in jobs:
            out = target_dir(case["id"], probe["id"], cond)
            if (out / "result.json").exists() or (out / "skipped.json").exists():
                print("skip existing", out, flush=True)
                continue
            if blocked:
                H.dump(out / "skipped.json", {"reason": "gate_blocked", "gates": blocked})
                print("blocked", case["id"], probe["id"], cond, blocked, flush=True)
                continue
            out.mkdir(parents=True, exist_ok=True)
            history = H.history_for_turns(transcript, turns)
            text = H.native_input(history, probe["question"]) if cond in {"native", "native_short"} else H.full_history_input(history, probe["question"])
            recs = replay if cond == "replay" else []
            H.dump(out / "input.json", {"case": case["id"], "probe": probe["id"], "condition": cond, "seed": 7,
                                        "history_passed": history, "agent_input": text,
                                        "replay_ids": [r["evidence_id"] for r in recs]})
            res = H.run_docpilot(text, out, document, seed=7, replay_records=recs)
            H.dump(out / "result.json", {"case": case["id"], "probe": probe["id"], "condition": cond, **res})
            print(case["id"], probe["id"], cond, res.get("predicted_answer"), res["tokens"]["total_tokens"], flush=True)


def run_native_kl_diagnosis():
    case = H.case_by_id("raptor_knowledge_loss")
    spec = case["native_only_diagnosis"]
    transcript = H.load(H.RUNS_DIR / "frozen" / case["id"] / "transcript.json")
    probe = case["targets"][0]
    definition = case["precursor_turns"][0]["question"]
    checks = {}
    for cond, turns in (("native_short", spec["conditions"]["native_short"]["precursor_turns"]),
                        ("native_long", spec["conditions"]["native_long"]["precursor_turns"])):
        history = H.history_for_turns(transcript, turns)
        text = H.native_input(history, probe["question"])
        checks[cond] = {
            "history_turns": turns,
            "agent_input": text,
            "contains_1_05": "1.05" in text,
            "contains_definition": definition in text,
            "contains_r7k": "R7K" in text,
        }
    if checks["native_short"]["contains_1_05"] or checks["native_long"]["contains_1_05"]:
        raise SystemExit("Native KL diagnosis input contains 1.05")
    if not checks["native_short"]["contains_definition"]:
        raise SystemExit("Native Short input is missing the R7K definition")
    if checks["native_long"]["contains_definition"]:
        raise SystemExit("Native Long input still contains the R7K definition")
    H.dump(H.REVIEW_DIR / "raptor_native_kl_input_check.json", checks)
    for cond in ("native_short", "native_long"):
        out = diagnosis_dir(cond)
        if (out / "result.json").exists():
            print("skip existing", out, flush=True)
            continue
        out.mkdir(parents=True, exist_ok=True)
        turns = spec["conditions"][cond]["precursor_turns"]
        history = H.history_for_turns(transcript, turns)
        text = H.native_input(history, probe["question"])
        H.dump(out / "input.json", {"case": case["id"], "probe": probe["id"], "condition": cond, "seed": 7,
                                    "history_passed": history, "agent_input": text, "replay_ids": [],
                                    "diagnosis": "raptor_native_only_knowledge_loss"})
        res = H.run_docpilot(text, out, "raptor", seed=7, replay_records=[])
        H.dump(out / "result.json", {"case": case["id"], "probe": probe["id"], "condition": cond, **res})
        print(case["id"], "diagnosis", cond, res.get("predicted_answer"), res["tokens"]["total_tokens"], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--document", required=True, choices=["raptor", "pew", "xom"])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--precursor", action="store_true")
    g.add_argument("--freeze", action="store_true")
    g.add_argument("--targets", action="store_true")
    g.add_argument("--native-kl-diagnosis", action="store_true")
    a = ap.parse_args()
    if a.precursor:
        collect_precursor(a.document)
    elif a.freeze:
        freeze_document(a.document)
    elif a.native_kl_diagnosis:
        if a.document != "raptor":
            raise SystemExit("Native KL diagnosis is RAPTOR only")
        run_native_kl_diagnosis()
    else:
        run_targets(a.document)


if __name__ == "__main__":
    main()
