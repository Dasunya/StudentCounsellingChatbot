from pathlib import Path
import hashlib
import json

from pypdf import PdfReader

BASE = Path(__file__).resolve().parent
PDF_DIR = BASE / "knowledge_base"
DATA_DIR = BASE / "data"
DATA_DIR.mkdir(exist_ok=True)
sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))


def chunk_id(source, page, text):
    value = f"{source}\n{page}\n{text}".encode("utf-8")
    return hashlib.sha256(value).hexdigest()


def main():
    chunks = []
    for path in sorted(PDF_DIR.glob("*.pdf")):
        if path.name not in sources:
            print(f"Skipping unregistered source: {path.name}")
            continue
        reader = PdfReader(path)
        for page_number, page in enumerate(reader.pages, 1):
            if path.name == "WHOstressGuide.pdf" and page_number <= 12:
                continue
            words = (page.extract_text() or "").split()
            for start in range(0, len(words), 150):
                text = " ".join(words[start:start + 180])
                if text:
                    chunks.append({
                        "id": chunk_id(path.name, page_number, text),
                        "source": path.name,
                        "page": page_number,
                        "text": text,
                        "scope": sources[path.name]["scope"],
                    })
                if start + 180 >= len(words):
                    break
        print(f"Read {path.name}")

    temp = DATA_DIR / "chunks.jsonl.tmp"
    with temp.open("w", encoding="utf-8") as output:
        for chunk in chunks:
            output.write(json.dumps(chunk, ensure_ascii=False) + "\n")
    temp.replace(DATA_DIR / "chunks.jsonl")
    print(f"Prepared {len(chunks)} chunks.")


if __name__ == "__main__":
    main()
