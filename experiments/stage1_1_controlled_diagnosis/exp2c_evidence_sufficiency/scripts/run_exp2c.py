"""Experiment 2c: Evidence Sufficiency. Usage: python scripts/run_exp2c.py --case case1_sufficient --condition A_empty_store"""
import argparse, asyncio, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
STAGE = ROOT.parent
sys.path.insert(0, str(STAGE / "scripts"))
import harness as H

SPEC = H.load(STAGE / "config" / "exp2_evidence_bottleneck.json")
PRE = H.load(ROOT / "config" / "exp2c_preregistration.json")
SOURCES = H.load(ROOT / "config" / "exp2c_evidence_sources.json")
CASES = list(PRE["cases"])
CONDS = list(PRE["conditions"])
REPLAY = {"A_empty_store": None, "B_page39_replay": "B_page39", "C_page3_replay": "C_page3"}


def agent_input(case):
    return H.full_history_input(SPEC["fixed_history"], PRE["cases"][case]["target_question"])


def records_for(cond):
    key = REPLAY[cond]
    return [] if key is None else SOURCES[key]["records"]


def run_one(case, cond):
    out = ROOT / "runs" / case / cond
    if (out / "result.json").exists():
        raise SystemExit(f"{out} already has a result; Experiment 2c pilot runs are not repeated")
    out.mkdir(parents=True, exist_ok=True)
    text = agent_input(case)
    recs = records_for(cond)
    H.dump(out / "input.json", {
        "case": case, "condition": cond, "seed": PRE["seed"],
        "history_passed": SPEC["fixed_history"], "agent_input": text,
        "replay_ids": [r["evidence_id"] for r in recs],
    })
    res = run_agent(text, out, recs, seed=PRE["seed"])
    if res.get("seed") != PRE["seed"]:
        raise SystemExit(f"seed mismatch: expected {PRE['seed']}, got {res.get('seed')}")
    H.dump(out / "result.json", {"case": case, "condition": cond, **res})
    print(case, cond, res.get("predicted_answer"), res["tokens"]["total_tokens"], res["runtime_seconds"], flush=True)


def run_agent(agent_input, out, records, seed):
    cfg, mineru = H.setup(out, seed=seed)
    from app.cli import _build_agent, _format_result, _resolve_mineru_content_dir
    from app.run_logger import RunLogger
    from app.schema import BudgetState, EvidenceRecord
    from app.workflow.mineru_env import MineruDocumentEnvironment

    logger = RunLogger(out / "agent.log")
    calls, decisions = [], []
    prepared = {"done": False}
    t0 = time.perf_counter()
    try:
        env = MineruDocumentEnvironment.from_mineru_output_dir(
            _resolve_mineru_content_dir(mineru), doc_id=H.DOC, workspace_dir=cfg.output.workspace_dir)
        agent = _build_agent(cfg)
        H.record_calls(agent.llm, calls)
        think = agent.think

        async def observed_think(state, env_):
            if not prepared["done"]:
                if state.evidence_store:
                    raise RuntimeError("Evidence Store was not empty before the intervention")
                for rec in records:
                    state.add_evidence(EvidenceRecord(
                        evidence_id=rec["evidence_id"], node_id=rec["node_id"], page=rec["page"],
                        modality=rec["modality"], content=rec["content"],
                        provenance=rec["provenance"], confidence=rec.get("confidence", 1.0),
                    ))
                prepared["done"] = True
                H.dump(out / "initial_evidence_store.json", {k: v.to_dict() for k, v in state.evidence_store.items()})
                H.dump(out / "initial_state.json", {
                    "evidence_ids": list(state.evidence_store),
                    "evidence_state": state.evidence_state,
                    "candidate_pages": state.metadata.get("candidate_pages"),
                    "navigation": state.metadata.get("navigation"),
                })
            snap = {"step": state.budget.step_used + 1,
                    "available_actions": [t["function"]["name"] for t in agent._available_tools(state)],
                    "evidence_store": list(state.evidence_store),
                    "evidence_state": state.evidence_state}
            decisions.append(snap)
            action = await think(state, env_)
            snap.update(chosen=action.action_type, thought=action.intent, args=action.args)
            return action

        agent.think = observed_think
        state = asyncio.run(agent.solve(question=agent_input, env=env,
                                        document_ids=sorted({n.doc_id for n in env.nodes.values()}),
                                        budget=BudgetState(**cfg.budget.__dict__), logger=logger))
    finally:
        logger.close()
        H.dump(out / "llm_calls.json", calls)
        H.dump(out / "decisions.json", decisions)
    if not prepared["done"]:
        raise RuntimeError("Initial state was not recorded before the first think()")
    st = state.to_dict()
    H.dump(out / "state.json", st)
    H.dump(out / "trace.json", st["history"])
    H.dump(out / "evidence_store.json", st["evidence_store"])
    cited = (st.get("candidate_answer") or {}).get("supporting_evidence_ids") or []
    H.dump(out / "cited_evidence.json", {
        "supporting_evidence_ids": cited,
        "records": {i: st["evidence_store"].get(i) for i in cited},
    })
    res = _format_result(state, show_state=False)
    init = H.load(out / "initial_state.json")
    return {**res, "seed": cfg.llm.seed, "runtime_seconds": round(time.perf_counter() - t0, 3),
            "tokens": H.token_totals(calls),
            "initial_evidence_ids": init["evidence_ids"],
            "initial_evidence_state": init["evidence_state"],
            "first_action": decisions[0]["chosen"] if decisions else None,
            "initial_available_actions": decisions[0]["available_actions"] if decisions else []}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", choices=CASES)
    ap.add_argument("--condition", choices=CONDS)
    a = ap.parse_args()
    if a.case and a.condition:
        return run_one(a.case, a.condition)
    if a.case or a.condition:
        raise SystemExit("provide both --case and --condition, or neither")
    logs = ROOT / "runner_logs"
    logs.mkdir(exist_ok=True)
    procs = {}
    for case in CASES:
        for cond in CONDS:
            key = f"{case}__{cond}"
            fh = open(logs / f"{key}.log", "w")
            procs[key] = subprocess.Popen(
                [sys.executable, "-W", "ignore", __file__, "--case", case, "--condition", cond],
                stdout=fh, stderr=subprocess.STDOUT)
    codes = {k: p.wait() for k, p in procs.items()}
    print(codes)
    sys.exit(max(codes.values()))


if __name__ == "__main__":
    main()
