"""Extract frozen precursor materials for manual gates. Does not call the API."""
from __future__ import annotations

import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H


def evidence_text(archive):
    parts = []
    for rec in archive:
        parts.append(json.dumps({"source_turn": rec.get("source_turn"), "evidence_id": rec.get("evidence_id"),
                                 "page": rec.get("page"), "modality": rec.get("modality"),
                                 "content": rec.get("content")}, ensure_ascii=False, default=str))
    return "\n".join(parts)


def main():
    document = sys.argv[1] if len(sys.argv) > 1 else "raptor"
    out = {"document": document, "cases": []}
    for case in H.CASES["cases"]:
        if case["document"] != document:
            continue
        freeze = H.RUNS_DIR / "frozen" / case["id"]
        transcript = H.load(freeze / "transcript.json")
        archive = H.load(freeze / "evidence_archive.json")
        assistants = [m for m in transcript if m["role"] == "assistant"]
        item = {
            "id": case["id"],
            "phenomenon": case["phenomenon"],
            "assistant_replies": assistants,
            "evidence_pages": sorted({r.get("page") for r in archive}),
            "evidence_ids": [r.get("evidence_id") for r in archive],
            "audit": H.load(freeze / "evidence_audit.json"),
            "evidence_text": evidence_text(archive),
        }
        if case["phenomenon"] == "knowledge_loss":
            hits = []
            blob = "\n".join(m["content"] for m in assistants)
            for pat in case.get("contamination_patterns") or []:
                if pat in blob:
                    hits.append(pat)
            item["automatic_contamination_hits"] = hits
            intermediate = []
            for pat in case.get("intermediate_patterns") or []:
                if pat in blob:
                    intermediate.append(pat)
            item["automatic_intermediate_hits"] = intermediate
        out["cases"].append(item)
        H.dump(H.REVIEW_DIR / "gates" / f"{case['id']}_materials.json", item)
    H.dump(H.REVIEW_DIR / "gates" / f"{document}_materials.json", out)
    print("wrote", document, "gate materials")


if __name__ == "__main__":
    main()
