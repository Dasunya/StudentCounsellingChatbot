"""Record local source inventory and summarize a completed assignment evaluation."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from pypdf import PdfReader

BASE = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run", help="Evaluation folder name under evaluation")
    args = parser.parse_args()
    run = BASE / "evaluation" / args.run
    catalog = json.loads((BASE / "sources.json").read_text(encoding="utf-8-sig"))
    chunks = [json.loads(line) for line in (BASE / "data/chunks.jsonl").read_text(encoding="utf-8").splitlines() if line]
    counts = Counter(c["source"] for c in chunks)
    inventory = []
    for name, meta in catalog.items():
        path = BASE / "knowledge_base" / name
        inventory.append({
            "file": name, "title": meta["title"], "scope": meta["scope"],
            "url": meta["url"], "pdf_pages": len(PdfReader(path).pages),
            "chunks": counts[name], "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        })
    with (run / "source_inventory.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(inventory[0]))
        writer.writeheader()
        writer.writerows(inventory)
    with (run / "results.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 21:
        raise ValueError(f"Expected 21 rows for the full evaluation, found {len(rows)}")
    on = {r["case"]: r for r in rows if r["ontology"] == "on"}
    off = {r["case"]: r for r in rows if r["ontology"] == "off"}
    pairs = []
    for case, r in off.items():
        left = {s["file"] for s in json.loads(on[case]["sources"] or "[]")}
        right = {s["file"] for s in json.loads(r["sources"] or "[]")}
        pairs.append({
            "case": case, "question": r["question"],
            "on_files": "; ".join(sorted(left)), "off_files": "; ".join(sorted(right)),
            "different_document_sets": left != right,
            "on_route": on[case]["route"], "off_route": r["route"],
        })
    with (run / "ontology_pairs.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(pairs[0]))
        writer.writeheader()
        writer.writerows(pairs)
    answers = [r for r in rows if r["route"] == "answer"]
    summary = {
        "documents": len(inventory), "indexed_chunk_count": len(chunks),
        "ontology_on_routes": dict(Counter(r["route"] for r in on.values())),
        "ontology_off_routes": dict(Counter(r["route"] for r in off.values())),
        "answer_routes": len(answers),
        "valid_citation_numbers": sum(r["citations_valid"].lower() == "true" for r in answers),
        "execution_errors": sum(bool(r["error"]) for r in rows),
        "ontology_pairs": len(pairs),
        "different_document_sets": sum(p["different_document_sets"] for p in pairs),
    }
    (run / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
