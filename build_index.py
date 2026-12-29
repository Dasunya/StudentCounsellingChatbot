from pathlib import Path
import json

import chromadb
import requests

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"


def main():
    chunks = [
        json.loads(line)
        for line in (DATA / "chunks.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    client = chromadb.PersistentClient(path=str(DATA / "chroma"))
    target = client.get_or_create_collection(
        name="student_resources_v3", embedding_function=None
    )
    existing = set(target.get(include=[])["ids"])
    cached = {}
    try:
        previous = client.get_collection(
            name="student_resources_v2", embedding_function=None
        ).get(include=["documents", "metadatas", "embeddings"])
        for doc, meta, vector in zip(
            previous["documents"], previous["metadatas"], previous["embeddings"]
        ):
            cached[(meta["source"], meta["page"], doc)] = vector.tolist()
    except Exception as error:
        print(f"Previous index unavailable ({type(error).__name__}); embedding as needed.")

    pending = [chunk for chunk in chunks if chunk["id"] not in existing]
    for start in range(0, len(pending), 8):
        batch = pending[start:start + 8]
        vectors = [cached.get((c["source"], c["page"], c["text"])) for c in batch]
        missing = [i for i, vector in enumerate(vectors) if vector is None]
        if missing:
            response = requests.post(
                "http://localhost:11434/api/embed",
                json={
                    "model": "nomic-embed-text",
                    "input": ["search_document: " + batch[i]["text"] for i in missing]
                },
                timeout=300
            )
            response.raise_for_status()
            for i, vector in zip(missing, response.json()["embeddings"]):
                vectors[i] = vector
        if any(vector is None for vector in vectors):
            raise RuntimeError("Ollama returned fewer embeddings than expected.")
        target.upsert(
            ids=[c["id"] for c in batch],
            documents=[c["text"] for c in batch],
            embeddings=vectors,
            metadatas=[
                {"source": c["source"], "page": c["page"], "scope": c["scope"]}
                for c in batch
            ]
        )
        print(f"Indexed {min(start + 8, len(pending))}/{len(pending)} pending chunks")

    print(f"Index student_resources_v3 contains {target.count()} chunks.")
    extra = existing - {chunk["id"] for chunk in chunks}
    if extra:
        print(f"Note: {len(extra)} older chunks remain in the index.")


if __name__ == "__main__":
    main()
