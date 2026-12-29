"""Collect real local model and index results for the evidence guide."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import json
import time

import chromadb
import requests

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "evidence"
OLLAMA = "http://localhost:11434"

def main():
    record = {"captured_utc": datetime.now(timezone.utc).isoformat()}
    tags = requests.get(OLLAMA + "/api/tags", timeout=15)
    tags.raise_for_status()
    record["installed_models"] = [
        {"name": m["name"], "bytes": m["size"]} for m in tags.json()["models"]
    ]
    start = time.perf_counter()
    answer = requests.post(OLLAMA + "/api/generate", json={
        "model": "qwen2.5:3b", "prompt": "Say hello in one short sentence.",
        "stream": False, "options": {"num_predict": 40}
    }, timeout=300)
    answer.raise_for_status()
    result = answer.json()
    record["local_model_check"] = {
        "model": result["model"], "response": result["response"],
        "elapsed_seconds": round(time.perf_counter() - start, 1)
    }
    client = chromadb.PersistentClient(path=str(BASE / "data" / "chroma"))
    collection = client.get_collection("student_resources_v3", embedding_function=None)
    record["index"] = {
        "collection": "student_resources_v3", "count": collection.count(),
        "sources": dict(Counter(m["source"] for m in collection.get(include=["metadatas"])["metadatas"]))
    }
    (OUT / "project-checks.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    print(json.dumps(record, indent=2))

if __name__ == "__main__":
    main()
