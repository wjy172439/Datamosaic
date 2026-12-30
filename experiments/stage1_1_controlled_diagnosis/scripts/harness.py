"""Shared harness for Stage 1.1. Observes DocPilot without changing its behavior."""
from __future__ import annotations

import ast, asyncio, hashlib, json, os, sys, time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
CONFIG_DIR, RUNS_DIR, REVIEW_DIR = ROOT / "config", ROOT / "runs", ROOT / "review"
DOC = "BESTBUY_2023_10K.pdf"


def _find(env, *candidates):
    if os.environ.get(env):
        return Path(os.environ[env]).resolve()
    for c in candidates:
        if c.exists():
            return c.resolve()
    raise FileNotFoundError(f"Set {env}; none of {[str(c) for c in candidates]} exists")


def docpilot_root():
    return _find("DOCPILOT_ROOT", ROOT.parents[1] / "module/DocPilot",
                 Path("/home/wangjiayang/新项目/DataMosaic/module/DocPilot"))


def mineru_dir():
    rel = "environment/mineru/MMLongBench-Doc/BESTBUY_2023_10K"
    return _find("DOCPILOT_MINERU_DIR", ROOT.parent / "runs" / rel, ROOT.parent / "bestbuy_2023_10k/runs" / rel)


def dump(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, indent=2, default=str)
    path.write_text(text.encode("utf-8", "backslashreplace").decode("utf-8"), encoding="utf-8")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def native_input(history, question):
    src = (docpilot_root() / "demo/chat/backend/main.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "conversation_to_question")
    ns = {"HTTPException": lambda **kw: ValueError(kw)}
    exec(compile(ast.Module([fn], []), "demo/chat/backend/main.py", "exec"), ns)
    msgs = history + [{"role": "user", "content": question}]
    return ns["conversation_to_question"]([SimpleNamespace(**m) for m in msgs])


def full_history_input(history, question):
    lines = "\n".join(f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}" for m in history)
    return f"Conversation context:\n{lines}\n\nCurrent question:\n{question}"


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


def setup(out, seed=None):
    """Enter an isolated working directory for one run so no caches are shared."""
    root, mineru = docpilot_root(), mineru_dir()
    sys.path.insert(0, str(root))
    work = out / "workspace"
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


def run_docpilot(agent_input, out, seed=None):
    cfg, mineru = setup(out, seed=seed)
    from app.cli import _build_agent, _format_result, _resolve_mineru_content_dir
    from app.run_logger import RunLogger
    from app.schema import BudgetState
    from app.workflow.mineru_env import MineruDocumentEnvironment

    logger = RunLogger(out / "agent.log")
    calls, decisions = [], []
    t0 = time.perf_counter()
    try:
        env = MineruDocumentEnvironment.from_mineru_output_dir(
            _resolve_mineru_content_dir(mineru), doc_id=DOC, workspace_dir=cfg.output.workspace_dir)
        agent = _build_agent(cfg)
        record_calls(agent.llm, calls)
        think = agent.think

        async def observed_think(state, env_):
            snap = {"step": state.budget.step_used + 1,
                    "available_actions": [t["function"]["name"] for t in agent._available_tools(state)],
                    "evidence_store": list(state.evidence_store)}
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
        dump(out / "llm_calls.json", calls)
        dump(out / "decisions.json", decisions)
    st = state.to_dict()
    dump(out / "state.json", st)
    dump(out / "trace.json", st["history"])
    dump(out / "evidence_store.json", st["evidence_store"])
    res = _format_result(state, show_state=False)
    return {**res, "seed": cfg.llm.seed, "runtime_seconds": round(time.perf_counter() - t0, 3), "tokens": token_totals(calls)}


DIRECT_SYSTEM = ('Answer the current question using the conversation context. Return ONLY a JSON object: '
                 '{"answer": "...", "rationale": "..."}')


def run_direct(agent_input, out, seed=None):
    cfg, _ = setup(out, seed=seed)
    from app.llm import LLMClient
    llm = LLMClient(cfg.llm)
    calls = []
    record_calls(llm, calls)
    t0 = time.perf_counter()
    try:
        payload = llm.generate_json(DIRECT_SYSTEM, agent_input)
    finally:
        dump(out / "llm_calls.json", calls)
    return {"predicted_answer": str(payload.get("answer", "")), "rationale": payload.get("rationale"),
            "seed": cfg.llm.seed, "steps_used": 0, "runtime_seconds": round(time.perf_counter() - t0, 3),
            "tokens": token_totals(calls)}
