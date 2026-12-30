"""Experiment 2b: Historical Evidence Replay. Usage: python scripts/run_exp2b.py --condition B_relevant_replay"""
import argparse, asyncio, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
STAGE = ROOT.parent
sys.path.insert(0, str(STAGE / "scripts"))
import harness as H

SPEC = H.load(STAGE / "config" / "exp2_evidence_bottleneck.json")
PRE = H.load(ROOT / "config" / "exp2b_preregistration.json")
SOURCES = H.load(ROOT / "config" / "exp2b_evidence_sources.json")
CONDS = {
    "B_relevant_replay": "relevant_replay",
    "C_irrelevant_replay": "irrelevant_replay",
}


def agent_input():
    return H.full_history_input(SPEC["fixed_history"], SPEC["target_question"])


def records_for(cond):
    return SOURCES[CONDS[cond]]["records"]


def run_one(cond):
    out = ROOT / "runs" / cond
    if (out / "result.json").exists():
        raise SystemExit(f"{out} already has a result; Experiment 2b pilot runs are not repeated")
    out.mkdir(parents=True, exist_ok=True)
    text = agent_input()
    H.dump(out / "input.json", {
        "condition": cond, "seed": PRE["seed"], "history_passed": SPEC["fixed_history"],
        "agent_input": text, "replay_source": SOURCES[CONDS[cond]]["source_task"],
        "replay_ids": [r["evidence_id"] for r in records_for(cond)],
    })
    res = run_replay(text, out, records_for(cond), seed=PRE["seed"])
    if res.get("seed") != PRE["seed"]:
        raise SystemExit(f"seed mismatch: expected {PRE['seed']}, got {res.get('seed')}")
    H.dump(out / "result.json", {"condition": cond, **res})
    print(cond, res.get("predicted_answer"), res["tokens"]["total_tokens"], res["runtime_seconds"], flush=True)


def run_replay(agent_input, out, records, seed):
    cfg, mineru = H.setup(out, seed=seed)
    from app.cli import _build_agent, _format_result, _resolve_mineru_content_dir
    from app.run_logger import RunLogger
    from app.schema import BudgetState, EvidenceRecord
    from app.workflow.mineru_env import MineruDocumentEnvironment

    logger = RunLogger(out / "agent.log")
    calls, decisions = [], []
    injected = {"done": False}
    t0 = time.perf_counter()
    try:
        env = MineruDocumentEnvironment.from_mineru_output_dir(
            _resolve_mineru_content_dir(mineru), doc_id=H.DOC, workspace_dir=cfg.output.workspace_dir)
        agent = _build_agent(cfg)
        H.record_calls(agent.llm, calls)
        think = agent.think

        async def observed_think(state, env_):
            if not injected["done"]:
                if state.evidence_store:
                    raise RuntimeError("Evidence Store was not empty before replay")
                for rec in records:
                    state.add_evidence(EvidenceRecord(
                        evidence_id=rec["evidence_id"], node_id=rec["node_id"], page=rec["page"],
                        modality=rec["modality"], content=rec["content"],
                        provenance=rec["provenance"], confidence=rec.get("confidence", 1.0),
                    ))
                injected["done"] = True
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
    if not injected["done"]:
        raise RuntimeError("Replay did not run before the first think()")
    st = state.to_dict()
    H.dump(out / "state.json", st)
    H.dump(out / "trace.json", st["history"])
    H.dump(out / "evidence_store.json", st["evidence_store"])
    H.dump(out / "cited_evidence.json", {
        "supporting_evidence_ids": (st.get("candidate_answer") or {}).get("supporting_evidence_ids"),
        "records": {i: st["evidence_store"].get(i) for i in ((st.get("candidate_answer") or {}).get("supporting_evidence_ids") or [])},
    })
    res = _format_result(state, show_state=False)
    return {**res, "seed": cfg.llm.seed, "runtime_seconds": round(time.perf_counter() - t0, 3),
            "tokens": H.token_totals(calls),
            "initial_evidence_ids": list(H.load(out / "initial_evidence_store.json")),
            "initial_evidence_state": H.load(out / "initial_state.json")["evidence_state"],
            "first_action": decisions[0]["chosen"] if decisions else None,
            "initial_available_actions": decisions[0]["available_actions"] if decisions else []}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", choices=list(CONDS))
    a = ap.parse_args()
    if a.condition:
        return run_one(a.condition)
    logs = ROOT / "runner_logs"
    logs.mkdir(exist_ok=True)
    procs = {}
    for c in CONDS:
        fh = open(logs / f"{c}.log", "w")
        procs[c] = subprocess.Popen([sys.executable, "-W", "ignore", __file__, "--condition", c],
                                    stdout=fh, stderr=subprocess.STDOUT)
    codes = {c: p.wait() for c, p in procs.items()}
    print(codes)
    sys.exit(max(codes.values()))


if __name__ == "__main__":
    main()
