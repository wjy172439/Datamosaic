"""Recompute Revision 2 Decision Visibility and repeated pages. Does not overwrite metrics.csv."""
from __future__ import annotations

import csv, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H


def prompt_text(path):
    data = H.load(path)
    texts = []
    for msg in (data.get("request") or {}).get("messages") or []:
        content = msg.get("content")
        if isinstance(content, str):
            texts.append(content)
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and part.get("type") == "text":
                    texts.append(part.get("text") or "")
    return "\n".join(texts)


def evidence_snippets(archive):
    snippets = []
    for rec in archive:
        content = rec.get("content")
        blob = json.dumps(content, ensure_ascii=False) if not isinstance(content, str) else content
        snippets.append(blob)
        if isinstance(content, dict):
            for key in ("html", "caption", "text", "footnote"):
                val = content.get(key)
                if isinstance(val, str) and val.strip():
                    snippets.append(val)
    return snippets


def distinctive_content_visible(prompt, archive, history_answers):
    history_blob = "\n".join(history_answers)
    for snippet in evidence_snippets(archive):
        text = snippet.strip()
        if len(text) < 12:
            continue
        if text in history_blob:
            continue
        if text in prompt:
            return True, text[:120]
    # distinctive numeric facts that appear in evidence but not in the historical assistant answer
    markers = []
    joined = "\n".join(evidence_snippets(archive))
    for marker in ("18.15%", "18.15", "56.6%", "19.20%"):
        if marker in joined and marker not in history_blob and marker in prompt:
            markers.append(marker)
    return (True, ",".join(markers)) if markers else (False, "")


def pages_from_trace(trace):
    browse, extract = set(), set()
    for step in trace or []:
        action = (step.get("action") or {}).get("action_type")
        payload = ((step.get("observation") or {}).get("payload") or {})
        if action == "navigate":
            for key in ("target_pages", "page_set"):
                for page in payload.get(key) or []:
                    if isinstance(page, int):
                        browse.add(page)
        elif action == "extract":
            for page in payload.get("pages") or []:
                if isinstance(page, int):
                    extract.add(page)
            args = (step.get("action") or {}).get("args") or {}
            for item in args.get("candidate_pages") or []:
                if isinstance(item, dict) and isinstance(item.get("page"), int):
                    extract.add(item["page"])
                elif isinstance(item, int):
                    extract.add(item)
    return sorted(browse), sorted(extract)


def yn(flag):
    return "yes" if flag else "no"


def main():
    rows = []
    vis_rows = []
    target_root = H.RUNS_DIR / "targets"
    for case in H.CASES["cases"]:
        if case["document"] != "raptor":
            continue
        freeze = H.RUNS_DIR / "frozen" / case["id"]
        archive = H.load(freeze / "evidence_archive.json")
        hist_pages = sorted({r.get("page") for r in archive if r.get("page") is not None})
        transcript = H.load(freeze / "transcript.json")
        history_answers = [m["content"] for m in transcript if m["role"] == "assistant"]
        case_dir = target_root / case["id"]
        if not case_dir.exists():
            continue
        for probe_dir in sorted(p for p in case_dir.iterdir() if p.is_dir()):
            for cond_dir in sorted(p for p in probe_dir.iterdir() if p.is_dir()):
                status = "completed" if (cond_dir / "result.json").exists() else (
                    "skipped_contaminated" if (cond_dir / "skipped.json").exists() else "missing")
                rec = {
                    "case_id": case["id"],
                    "probe": probe_dir.name,
                    "condition": cond_dir.name,
                    "status": status,
                    "historical_evidence_pages": hist_pages,
                    "browse_pages": [],
                    "extract_pages": [],
                    "repeated_browse_pages": [],
                    "repeated_extract_pages": [],
                    "historical_answer_visible": "",
                    "replay_evidence_id_visible": "",
                    "evidence_content_visible": "",
                    "evidence_content_marker": "",
                }
                if status == "completed":
                    prompt = prompt_text(cond_dir / "initial_decision_prompt.json")
                    inp = H.load(cond_dir / "input.json")
                    replay_ids = inp.get("replay_ids") or []
                    hist_visible = any(ans and ans in prompt for ans in history_answers)
                    id_visible = any(eid and eid in prompt for eid in replay_ids)
                    content_visible, marker = distinctive_content_visible(prompt, archive, history_answers)
                    browse, extract = pages_from_trace(H.load(cond_dir / "trace.json"))
                    rec.update({
                        "browse_pages": browse,
                        "extract_pages": extract,
                        "repeated_browse_pages": [p for p in browse if p in hist_pages],
                        "repeated_extract_pages": [p for p in extract if p in hist_pages],
                        "historical_answer_visible": yn(hist_visible),
                        "replay_evidence_id_visible": yn(id_visible),
                        "evidence_content_visible": yn(content_visible),
                        "evidence_content_marker": marker,
                    })
                    vis_rows.append({
                        "case_id": case["id"],
                        "probe": probe_dir.name,
                        "condition": cond_dir.name,
                        "historical_answer_visible": yn(hist_visible),
                        "replay_evidence_id_visible": yn(id_visible),
                        "evidence_content_visible": yn(content_visible),
                        "replay_ids": replay_ids,
                        "history_answers": history_answers,
                        "prompt_source": "initial_decision_prompt.json first react_decision",
                    })
                rows.append(rec)
    H.dump(H.REVIEW_DIR / "raptor_revision2_visibility.json", vis_rows)
    H.dump(H.REVIEW_DIR / "raptor_revision2_repeated_pages.json", rows)
    csv_path = H.ROOT / "metrics_revision2_raptor.csv"
    fields = ["case_id", "probe", "condition", "status", "historical_evidence_pages",
              "browse_pages", "extract_pages", "repeated_browse_pages", "repeated_extract_pages",
              "historical_answer_visible", "replay_evidence_id_visible", "evidence_content_visible"]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for rec in rows:
            w.writerow({k: json.dumps(rec[k], ensure_ascii=False) if isinstance(rec[k], list) else rec[k] for k in fields})
    print("wrote", csv_path)


if __name__ == "__main__":
    main()
