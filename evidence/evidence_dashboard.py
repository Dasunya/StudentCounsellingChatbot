"""Local, read-only evidence viewer for the chatbot's real project data."""
from collections import Counter
from pathlib import Path
import json
import time

import chromadb
import requests
import streamlit as st
from rdflib import Graph, Namespace, RDFS, RDF

BASE = Path(__file__).resolve().parents[1]
OLLAMA = "http://localhost:11434"
C = Namespace("http://example.org/counselling#")
st.set_page_config(page_title="Mira project evidence", layout="wide")
st.title("Mira project evidence")
st.caption("Local diagnostic view of the running project. Values are read from the project and Ollama.")
section = st.radio("Evidence view", ["E2 · Ollama", "E3 · Knowledge base", "E5 · Ontology"], horizontal=True)

if section.startswith("E2"):
    st.subheader("Local Ollama models")
    try:
        response = requests.get(OLLAMA + "/api/tags", timeout=10)
        response.raise_for_status()
        models = response.json().get("models", [])
        st.success("Ollama responded on localhost:11434")
        st.table([{"Model": m["name"], "Size (GB)": round(m["size"] / 1e9, 2)} for m in models])
        if st.button("Run a short local model check"):
            started = time.perf_counter()
            with st.spinner("Running the local model..."):
                result = requests.post(OLLAMA + "/api/generate", json={
                    "model": "qwen2.5:3b", "prompt": "Say hello in one short sentence.",
                    "stream": False, "options": {"num_predict": 40}
                }, timeout=300)
                result.raise_for_status()
                data = result.json()
            st.session_state["model_check"] = (data["model"], data["response"], round(time.perf_counter()-started, 1))
        if "model_check" in st.session_state:
            model, answer, seconds = st.session_state["model_check"]
            st.write("Model used", model)
            st.write("Response", answer)
            st.caption(f"Elapsed time: {seconds} seconds")
    except requests.RequestException as error:
        st.error(f"Local Ollama check failed: {error}")

elif section.startswith("E3"):
    st.subheader("Documents and vector index")
    files = sorted((BASE / "knowledge_base").glob("*.pdf"))
    st.table([{"PDF": f.name, "Size (KB)": round(f.stat().st_size / 1024, 1)} for f in files])
    client = chromadb.PersistentClient(path=str(BASE / "data" / "chroma"))
    collection = client.get_collection("student_resources_v3", embedding_function=None)
    st.metric("Indexed chunks", collection.count())
    metadata = collection.get(include=["metadatas"])["metadatas"]
    counts = Counter(m.get("source", "unknown") for m in metadata)
    st.table([{"Source": name, "Indexed chunks": count} for name, count in sorted(counts.items())])
    st.caption("Counts are read from the persistent Chroma collection.")

else:
    st.subheader("Ontology relationships")
    graph = Graph().parse(BASE / "ontology.ttl", format="turtle")
    st.caption(f"Source: ontology.ttl · {len(graph)} RDF triples")
    # Display a focused projection of actual triples for two example concerns.
    concerns = [C.ExamStress, C.AcademicDifficulty]
    predicates = [RDF.type, C.recommendsResource, C.supportedBy]
    nodes, edges = {}, []
    for subject in concerns:
        for predicate in predicates:
            for obj in graph.objects(subject, predicate):
                for node in (subject, obj):
                    label = graph.value(node, RDFS.label) or str(node).split("#")[-1]
                    nodes[str(node)] = str(label)
                edges.append((str(subject), str(predicate).split("#")[-1], str(obj)))
    lines = ['digraph ontology {', 'rankdir=LR;', 'node [shape=box, style=rounded];']
    for uri, label in nodes.items():
        lines.append(f"{json.dumps(uri)} [label={json.dumps(label)}];")
    for source, relation, target in edges:
        lines.append(f"{json.dumps(source)} -> {json.dumps(target)} [label={json.dumps(relation)}];")
    lines.append("}")
    st.graphviz_chart("\n".join(lines), use_container_width=True)
    st.caption("Selected type, resource and support relationships for two concerns. The complete ontology is in ontology.ttl.")
