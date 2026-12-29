from rag import retrieve

if __name__ == "__main__":
    question = input("Question: ").strip()
    use_ontology = input("Enable ontology? [Y/n]: ").strip().lower() != "n"
    if question:
        passages, concern, services = retrieve(question, use_ontology)
        print(f"\nConcern: {concern}")
        for i, passage in enumerate(passages, 1):
            print(f"\n[{i}] {passage['source']} · PDF page {passage['page']}")
            print(f"Similarity: {passage['similarity']}\n{passage['text']}")
        for service in services:
            print(f"Related resource: {service['label']}")
