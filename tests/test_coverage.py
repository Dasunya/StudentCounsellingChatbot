import json
import unittest
from pathlib import Path

from pypdf import PdfReader
from rdflib import Graph, Namespace, RDF

BASE = Path(__file__).resolve().parents[1]
C = Namespace("http://example.org/counselling#")

class CoverageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((BASE / "sources.json").read_text(encoding="utf-8-sig"))
        cls.graph = Graph().parse(BASE / "ontology.ttl", format="turtle")

    def test_registered_pdfs_are_readable(self):
        for name, item in self.catalog.items():
            with self.subTest(source=name):
                self.assertTrue(item["url"].startswith("https://"))
                self.assertGreater(len(PdfReader(BASE / "knowledge_base" / name).pages), 0)

    def test_ontology_documents_have_registered_sources(self):
        for document in self.graph.subjects(RDF.type, C.GuidanceDocument):
            filename = self.graph.value(document, C.sourceFile)
            with self.subTest(document=str(document)):
                self.assertIn(str(filename), self.catalog)

    def test_external_guidance_is_scoped(self):
        for name in ("msstate_test_anxiety.pdf", "cpp_test_anxiety.pdf",
                     "iowa_test_anxiety.pdf", "gw_study_skills.pdf", "uwm_study_skills.pdf"):
            with self.subTest(source=name):
                self.assertEqual(self.catalog[name]["scope"], "general_guidance")

    def test_chunks_reference_registered_pages(self):
        chunks = [json.loads(line) for line in
                  (BASE / "data/chunks.jsonl").read_text(encoding="utf-8").splitlines() if line]
        pages = {name: len(PdfReader(BASE / "knowledge_base" / name).pages) for name in self.catalog}
        for chunk in chunks:
            with self.subTest(source=chunk["source"], page=chunk["page"]):
                self.assertIn(chunk["source"], pages)
                self.assertTrue(1 <= chunk["page"] <= pages[chunk["source"]])
                self.assertEqual(chunk["scope"], self.catalog[chunk["source"]]["scope"])

if __name__ == "__main__":
    unittest.main()
