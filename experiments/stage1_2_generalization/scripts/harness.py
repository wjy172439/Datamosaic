"""Stage 1.2 harness. Observes DocPilot without changing its behavior."""
from __future__ import annotations

import ast, asyncio, hashlib, json, os, sys, time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR, RUNS_DIR, REVIEW_DIR = ROOT / "config", ROOT / "runs", ROOT / "review"
CASES = json.loads((CONFIG_DIR / "cases_revision1.json").read_text(encoding="utf-8"))


def _find(env, *candidates):
    if os.environ.get(env):
        return Path(os.environ[env]).resolve()
    for c in candidates:
        if c and Path(c).exists():
            return Path(c).resolve()
    raise FileNotFoundError(f"Set {env}; none of {[str(c) for c in candidates]} exists")


def docpilot_root():
    return _find("DOCPILOT_ROOT", Path("/home/wangjiayang/新项目/DataMosaic/module/DocPilot"))


def mineru_dir(document):
    rel = CASES["documents"][document]["mineru_rel"]
    return _find("DOCPILOT_MINERU_DIR", ROOT / "environment" / rel,
                 Path("/data/wangjiayang/docpilot/stage1_2_generalization/environment") / rel)


def doc_id(document):
    return CASES["documents"][document]["doc_id"]


def dump(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, indent=2, default=str)
    path.write_text(text.encode("utf-8", "backslashreplace").decode("utf-8"), encoding="utf-8")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def case_by_id(case_id):
    return next(c for c in CASES["cases"] if c["id"] == case_id)


def native_input(history, question):
    src = (docpilot_root() / "demo/chat/backend/main.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "conversation_to_question")
    ns = {"HTTPException": lambda **kw: ValueError(kw)}
    exec(compile(ast.Module([fn], []), "demo/chat/backend/main.py", "exec"), ns)
    msgs = history + [{"role": "user", "content": question}]
    return ns["conversation_to_question"]([SimpleNamespace(**m) for m in msgs])


def full_history_input(history, question):
    if not history:
        return question
    lines = "\n".join(f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}" for m in history)
    return f"Conversation context:\n{lines}\n\nCurrent question:\n{question}"


def history_for_turns(transcript, turns=None):
    selected = transcript if turns is None else [m for m in transcript if m.get("turn") in set(turns)]
    return [{"role": m["role"], "content": m["content"]} for m in selected]


def _strip_images(value):
    if isinstance(value, dict):
        return {k: _strip_images(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_strip_images(v) for v in value]
    if isinstance(value, str) and value.startswith("data:image/"):
        return f"<image sha1={hashlib.sha1(value.encode()).hexdigest()[:12]} chars={len(value)}>"
    return value


def record_calls(llm, calls):
    comp = llm.client.chat.completions
    orig = comp.create

    def create(**kw):
        rec = {"index": len(calls) + 1, "step": llm.current_step, "source": llm.current_call_source,
               "request": _strip_images(kw)}
        calls.append(rec)
        t0 = time.perf_counter()
        try:
            resp = orig(**kw)
        except Exception as exc:
            rec.update(seconds=round(time.perf_counter() - t0, 3), error=f"{type(exc).__name__}: {exc}"[:1000])
            raise
        msg = resp.choices[0].message
        rec.update(seconds=round(time.perf_counter() - t0, 3), finish_reason=resp.choices[0].finish_reason,
                   content=msg.content, reasoning=getattr(msg, "reasoning_content", None),
                   usage=resp.usage.model_dump() if resp.usage else {})
        return resp

    comp.create = create


def token_totals(calls):
    t = {k: sum((c.get("usage") or {}).get(k) or 0 for c in calls) for k in ("prompt_tokens", "completion_tokens", "total_tokens")}
    t["reasoning_tokens"] = sum(((c.get("usage") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens") or 0 for c in calls)
    t["cached_tokens"] = sum(((c.get("usage") or {}).get("prompt_tokens_details") or {}).get("cached_tokens") or 0 for c in calls)
    t["llm_calls"] = len(calls)
    t["failed_calls"] = sum("error" in c for c in calls)
    return t


def setup(out, document, seed=None):
    root, mineru = docpilot_root(), mineru_dir(document)
    sys.path.insert(0, str(root))
    work = Path(out) / "workspace"
    work.mkdir(parents=True, exist_ok=True)
    os.chdir(work)
    from app.config import load_config
    cfg = load_config(CONFIG_DIR / "baseline.yaml")
    if seed is not None:
        cfg.llm.seed = int(seed)
    if not cfg.llm.api_key:
        raise SystemExit("DASHSCOPE_API_KEY is not set")
    cfg.output.workspace_dir = work
    return cfg, mineru


def evidence_fingerprint(rec):
    payload = json.dumps({"node_id": rec.get("node_id"), "page": rec.get("page"),
                          "modality": rec.get("modality"), "content": rec.get("content")},
                         ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha1(payload.encode()).hexdigest()


def aggregate_evidence(turn_stores):
    """Archive every precursor record. Build a replay list and mapping without dropping archive rows."""
    archive, mapping, replay = [], [], []
    seen_ids, seen_fp = {}, {}
    for turn, store in turn_stores:
        items = store.items() if isinstance(store, dict) else [(r.get("evidence_id"), r) for r in store]
        for eid, rec in items:
            rec = dict(rec)
            rec["evidence_id"] = rec.get("evidence_id") or eid
            rec["source_turn"] = turn
            rec["archive_index"] = len(archive)
            archive.append(rec)
            fp = evidence_fingerprint(rec)
            orig = rec["evidence_id"]
            if orig not in seen_ids:
                replay_id, action = orig, "keep"
                seen_ids[orig] = {"replay_id": replay_id, "fingerprint": fp, "source_turn": turn}
                seen_fp[fp] = replay_id
                injected = dict(rec)
                injected["evidence_id"] = replay_id
                replay.append(injected)
            elif seen_ids[orig]["fingerprint"] == fp or fp in seen_fp:
                replay_id, action = seen_fp.get(fp, seen_ids[orig]["replay_id"]), "duplicate"
            else:
                replay_id, action = f"{orig}::src_turn_{turn}", "conflict_remap"
                seen_ids[f"{orig}::src_turn_{turn}"] = {"replay_id": replay_id, "fingerprint": fp, "source_turn": turn}
                seen_fp[fp] = replay_id
                injected = dict(rec)
                injected["evidence_id"] = replay_id
                replay.append(injected)
            mapping.append({"archive_index": rec["archive_index"], "source_turn": turn,
                            "original_evidence_id": orig, "replay_evidence_id": replay_id,
                            "fingerprint": fp, "action": action})
    return {"archive": archive, "replay_records": replay, "mapping": mapping,
            "conflict_count": sum(m["action"] == "conflict_remap" for m in mapping),
            "duplicate_count": sum(m["action"] == "duplicate" for m in mapping)}


def run_docpilot(agent_input, out, document, seed=None, replay_records=None):
    cfg, mineru = setup(out, document, seed=seed)
    from app.cli import _build_agent, _format_result, _resolve_mineru_content_dir
    from app.run_logger import RunLogger
    from app.schema import BudgetState, EvidenceRecord
    from app.workflow.mineru_env import MineruDocumentEnvironment

    logger = RunLogger(Path(out) / "agent.log")
    calls, decisions = [], []
    prepared = {"done": False}
    t0 = time.perf_counter()
    try:
        env = MineruDocumentEnvironment.from_mineru_output_dir(
            _resolve_mineru_content_dir(mineru), doc_id=doc_id(document), workspace_dir=cfg.output.workspace_dir)
        agent = _build_agent(cfg)
        record_calls(agent.llm, calls)
        think = agent.think

        async def observed_think(state, env_):
            if not prepared["done"]:
                if state.evidence_store:
                    raise RuntimeError("Evidence Store was not empty before the first decision")
                for rec in replay_records or []:
                    state.add_evidence(EvidenceRecord(
                        evidence_id=rec["evidence_id"], node_id=rec["node_id"], page=rec["page"],
                        modality=rec["modality"], content=rec["content"],
                        provenance=rec["provenance"], confidence=rec.get("confidence", 1.0),
                    ))
                prepared["done"] = True
                dump(Path(out) / "initial_evidence_store.json", {k: v.to_dict() for k, v in state.evidence_store.items()})
                dump(Path(out) / "initial_state.json", {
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
        dump(Path(out) / "llm_calls.json", calls)
        dump(Path(out) / "decisions.json", decisions)
    if not prepared["done"]:
        raise RuntimeError("Initial state was not recorded before the first think()")
    if calls:
        dump(Path(out) / "initial_decision_prompt.json", calls[0])
    st = state.to_dict()
    dump(Path(out) / "state.json", st)
    dump(Path(out) / "trace.json", st["history"])
    dump(Path(out) / "evidence_store.json", st["evidence_store"])
    cited = (st.get("candidate_answer") or {}).get("supporting_evidence_ids") or []
    dump(Path(out) / "cited_evidence.json", {
        "supporting_evidence_ids": cited,
        "records": {i: st["evidence_store"].get(i) for i in cited},
    })
    res = _format_result(state, show_state=False)
    init = load(Path(out) / "initial_state.json")
    return {**res, "seed": cfg.llm.seed, "runtime_seconds": round(time.perf_counter() - t0, 3),
            "tokens": token_totals(calls),
            "initial_evidence_ids": init["evidence_ids"],
            "initial_evidence_state": init["evidence_state"],
            "first_action": decisions[0]["chosen"] if decisions else None,
            "initial_available_actions": decisions[0]["available_actions"] if decisions else []}
