"""Experiment 2: Evidence Bottleneck. Usage: python scripts/run_exp2.py --trial 2"""
import argparse, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H

SPEC = H.load(H.CONFIG_DIR / "exp2_evidence_bottleneck.json")
PROTOCOL = H.load(H.CONFIG_DIR / "exp2_repeat_protocol.json")


def agent_input(cond):
    hist, q = SPEC["fixed_history"], SPEC["target_question"]
    return H.native_input(hist, q) if cond == "native" else H.full_history_input(hist, q)


def out_dir(trial, cond):
    return H.RUNS_DIR / SPEC["experiment"] / f"trial_{trial:02d}" / cond


def trial_seed(trial):
    info = PROTOCOL["trials"].get(str(trial))
    if not info:
        raise SystemExit(f"trial {trial} is not registered in config/exp2_repeat_protocol.json")
    if info.get("rerun") is False or info.get("status") == "frozen":
        raise SystemExit(f"trial {trial} is frozen and must not be rerun")
    return int(info["seed"])


def run_one(trial, cond):
    seed = trial_seed(trial)
    out = out_dir(trial, cond)
    if (out / "result.json").exists():
        raise SystemExit(f"{out} already has a result; use a new trial number")
    out.mkdir(parents=True, exist_ok=True)
    text = agent_input(cond)
    passed = [m for m in SPEC["fixed_history"] if m["role"] == "user"][-4:] if cond == "native" else SPEC["fixed_history"]
    H.dump(out / "input.json", {"condition": cond, "trial": trial, "seed": seed, "history_passed": passed, "agent_input": text})
    runner = H.run_direct if cond == "direct_llm" else H.run_docpilot
    res = runner(text, out, seed=seed)
    if res.get("seed") != seed:
        raise SystemExit(f"seed mismatch: expected {seed}, got {res.get('seed')}")
    H.dump(out / "result.json", {"condition": cond, "trial": trial, **res})
    print(cond, f"seed={seed}", res.get("predicted_answer"), res["tokens"]["total_tokens"],
          res["tokens"].get("cached_tokens"), res["runtime_seconds"], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trial", type=int, required=True)
    ap.add_argument("--condition", choices=list(SPEC["conditions"]))
    a = ap.parse_args()
    trial_seed(a.trial)
    if a.condition:
        return run_one(a.trial, a.condition)
    logs = H.ROOT / "runner_logs"
    logs.mkdir(exist_ok=True)
    procs = {}
    for c in SPEC["conditions"]:
        fh = open(logs / f"exp2_trial{a.trial:02d}_{c}.log", "w")
        procs[c] = subprocess.Popen([sys.executable, "-W", "ignore", __file__, "--trial", str(a.trial), "--condition", c],
                                    stdout=fh, stderr=subprocess.STDOUT)
    codes = {c: p.wait() for c, p in procs.items()}
    print(codes)
    sys.exit(max(codes.values()))


if __name__ == "__main__":
    main()
