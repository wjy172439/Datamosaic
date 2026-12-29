"""Stage 1 conversational case study harness. Does not modify DocPilot."""
from __future__ import annotations

import argparse, ast, asyncio, copy, hashlib, json, os, sys, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
DOCPILOT = Path("/home/wangjiayang/新项目/DataMosaic/module/DocPilot")
CONFIG = HOME / "configs/docpilot.yaml"
MINERU = HOME / "runs/environment/mineru/MMLongBench-Doc/BESTBUY_2023_10K"
DOC = "BESTBUY_2023_10K.pdf"
RUNS = HERE / "runs"
CONDITIONS = ("independent", "native", "full_history")

sys.path.insert(0, str(DOCPILOT))
os.chdir(HERE)  # keep DocPilot's relative llm_images cache inside this experiment

from app.cli import _build_agent, _format_result, _json_dumps, _resolve_mineru_content_dir
from app.run_logger import RunLogger
from app.config import load_config
from app.schema import BudgetState
from app.workflow.mineru_env import MineruDocumentEnvironment


def load_native_converter():
    """Load the unmodified conversation_to_question from the DocPilot chat backend."""
    src = (DOCPILOT / "demo/chat/backend/main.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "conversation_to_question")
    ns = {"HTTPException": lambda **kw: ValueError(kw)}
    exec(compile(ast.Module([fn], []), "demo/chat/backend/main.py", "exec"), ns)
    return ns["conversation_to_question"]


conversation_to_question = load_native_converter()


def build_input(condition, history, question):
    """Return (agent_input, history messages actually passed to the agent)."""
    if condition == "independent" or not history:
        return question, []
    if condition == "native":
        msgs = history + [{"role": "user", "content": question}]
        text = conversation_to_question([SimpleNamespace(**m) for m in msgs])
        return text, [m for m in history if m["role"] == "user"][-4:]
    if condition == "full_history":
        lines = "\n".join(f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}" for m in history)
        return f"Conversation context:\n{lines}\n\nCurrent question:\n{question}", list(history)
    raise ValueError(condition)


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(_json_dumps(obj, indent=2), encoding="utf-8")
    tmp.replace(path)


def instrument(llm, calls):
    """Observe token usage on the OpenAI client without altering requests or responses."""
    comp = llm.client.chat.completions
    orig = comp.create

    def create(**kw):
        t0 = time.perf_counter()
        rec = {"step": llm.current_step, "source": llm.current_call_source, "model": kw.get("model")}
        try:
            resp = orig(**kw)
        except Exception as exc:
            rec.update(error=f"{type(exc).__name__}: {exc}"[:500], seconds=round(time.perf_counter() - t0, 3))
            calls.append(rec)
            raise
        u = resp.usage.model_dump() if resp.usage else {}
        rec.update(seconds=round(time.perf_counter() - t0, 3), finish_reason=resp.choices[0].finish_reason, usage=u)
        calls.append(rec)
        return resp

    comp.create = create


def run_agent(agent_input, out):
    cfg = load_config(CONFIG)
    cfg.output.workspace_dir = out / "workspace"
    cfg.output.workspace_dir.mkdir(parents=True, exist_ok=True)
    log = out / "agent.log"
    log.unlink(missing_ok=True)
    logger = RunLogger(log)
    calls = []
    t0 = time.perf_counter()
    try:
        env = MineruDocumentEnvironment.from_mineru_output_dir(
            _resolve_mineru_content_dir(MINERU), doc_id=DOC, workspace_dir=cfg.output.workspace_dir)
        agent = _build_agent(cfg)
        instrument(agent.llm, calls)
        state = asyncio.run(agent.solve(
            question=agent_input, env=env,
            document_ids=sorted({n.doc_id for n in env.nodes.values()}),
            budget=BudgetState(**cfg.budget.__dict__), logger=logger))
    finally:
        logger.close()
        dump(out / "llm_calls.json", calls)
    secs = round(time.perf_counter() - t0, 3)
    st = state.to_dict()
    dump(out / "state.json", st)
    dump(out / "trace.json", st["history"])
    dump(out / "evidence_store.json", st["evidence_store"])
    res = _format_result(state, show_state=False)
    tok = {k: sum((c.get("usage") or {}).get(k) or 0 for c in calls) for k in ("prompt_tokens", "completion_tokens", "total_tokens")}
    tok["llm_calls"] = len(calls)
    tok["failed_calls"] = sum("error" in c for c in calls)
    dump(out / "result.json", {**res, "agent_input": agent_input, "runtime_seconds": secs, "tokens": tok})


LOCKS: dict[str, threading.Lock] = {}
GUARD = threading.Lock()


def execute(agent_input):
    """Identical agent inputs share one execution, so shared prefixes are held constant."""
    key = hashlib.sha1(agent_input.encode()).hexdigest()[:12]
    out = RUNS / "executions" / key
    with GUARD:
        lock = LOCKS.setdefault(key, threading.Lock())
    with lock:
        if not (out / "result.json").exists():
            out.mkdir(parents=True, exist_ok=True)
            for attempt in range(2):
                try:
                    run_agent(agent_input, out)
                    break
                except Exception:
                    (out / f"error_{attempt}.txt").write_text(traceback.format_exc())
            else:
                raise RuntimeError(f"execution failed: {out}")
        return key, json.loads((out / "result.json").read_text())


def run_conversation(case_id, case, condition):
    history, turns = [], []
    for i, turn in enumerate(case["turns"], 1):
        agent_input, passed = build_input(condition, history, turn["question"])
        key, res = execute(agent_input)
        answer = res.get("predicted_answer") or "INSUFFICIENT_EVIDENCE"
        turns.append({"round": i, **turn, "history_available": copy.deepcopy(history), "history_passed": passed,
                      "agent_input": agent_input, "execution": key, "answer": res.get("predicted_answer"),
                      "rationale": res.get("rationale"), "verification": res.get("verification"),
                      "steps": res.get("steps_used"), "runtime_seconds": res["runtime_seconds"], "tokens": res["tokens"]})
        history += [{"role": "user", "content": turn["question"]}, {"role": "assistant", "content": str(answer)}]
        dump(RUNS / "conversations" / f"{case_id}.{condition}.json",
             {"case": case_id, "name": case["name"], "condition": condition, "turns": turns})
        print(f"[{case_id}/{condition}] r{i} {key} steps={res.get('steps_used')} {res['runtime_seconds']}s -> {str(answer)[:80]!r}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="+")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    cases = json.loads((HERE / "cases.json").read_text())
    jobs = [(c, cond) for c in a.cases for cond in CONDITIONS]
    with ThreadPoolExecutor(a.workers) as pool:
        futs = {pool.submit(run_conversation, c, cases[c], cond): (c, cond) for c, cond in jobs}
        for f, j in futs.items():
            if f.exception():
                print("FAILED", j, f.exception(), flush=True)


if __name__ == "__main__":
    main()
