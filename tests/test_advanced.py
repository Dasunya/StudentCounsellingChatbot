"""Offline regression tests for follow-ups, ontology traversal and chat UI."""
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from rdflib import Graph, Namespace, RDF, RDFS
from streamlit.testing.v1 import AppTest

import rag
from conversation import resolve_followup, is_contextless_followup

BASE = Path(__file__).resolve().parents[1]


class ConversationTests(unittest.TestCase):
    def test_explicit_followup_uses_topic(self):
        query, used = resolve_followup("Can you give me a practical example?",
                                       "How can I manage exam stress?")
        self.assertTrue(used)
        self.assertIn("exam stress", query)
        self.assertIn("practical example", query)

    def test_new_topic_is_independent(self):
        query, used = resolve_followup("How can I make a study schedule?", "Exam stress")
        self.assertFalse(used)
        self.assertNotIn("Exam stress", query)

    def test_no_context_is_not_invented(self):
        self.assertTrue(is_contextless_followup("Tell me more."))
        self.assertEqual(resolve_followup("Tell me more."), ("Tell me more.", False))

    def test_crisis_is_never_rewritten_as_followup(self):
        self.assertFalse(resolve_followup("I might hurt myself", "Exam stress")[1])
        self.assertTrue(rag.has_crisis_signal("I might hurt myself"))

    def test_repeated_followup_is_reported(self):
        with patch.object(rag, "_generate_answer", return_value="Try grounding. [1]"):
            answer = rag.generate_answer("Exam stress", [{"text": "Grounding"}],
                                         followup="Tell me more",
                                         previous_answer="Try grounding. [1]")
        self.assertIn("do not add further detail", answer)

    def test_exam_example_requires_supporting_passage(self):
        passages = [{"text": "Notice your thoughts, press your feet into the floor, "
                             "stretch and breathe, then refocus."}]
        answer = rag.generate_answer("Exam stress", passages, "Exam stress",
                                     followup="Can you give me an example?")
        self.assertIn("feet into the floor", answer)
        self.assertIn("[1]", answer)

    def test_adjustment_selects_actions_and_omits_other_campus(self):
        passages = [{"text": "Homesickness is common. Bring pictures of family and friends. "
                             "Talk to a trusted friend. Visit Salisbury for support."}]
        result = rag.adjustment_fallback(passages)
        self.assertIn("Bring pictures", result)
        self.assertIn("Talk to a trusted friend", result)
        self.assertNotIn("Salisbury", result)


class OntologyTests(unittest.TestCase):
    def test_subclass_instance_is_identified(self):
        c = Namespace("http://example.org/counselling#")
        graph = Graph()
        graph.add((c.AcademicConcern, RDFS.subClassOf, c.StudentConcern))
        graph.add((c.Example, RDF.type, c.AcademicConcern))
        graph.add((c.Example, c.keyword, __import__("rdflib").Literal("sample concern")))
        with patch.object(rag, "graph", graph):
            self.assertIn(c.Example, rag.instances_of(c.StudentConcern))
            self.assertEqual(rag.identify_concern("sample concern"), c.Example)
            self.assertIn(["AcademicConcern", "StudentConcern"],
                          rag.concern_class_paths(c.Example))

    def test_inverse_resource_fallback(self):
        c = Namespace("http://example.org/counselling#")
        graph = Graph()
        graph.add((c.Guide, RDF.type, c.GuidanceDocument))
        graph.add((c.Guide, c.hasConcern, c.Example))
        with patch.object(rag, "graph", graph):
            resources, route = rag.recommended_resources(c.Example)
            self.assertEqual(resources, [c.Guide])
            self.assertEqual(route, "inverse hasConcern")

    def test_real_ontology_has_explainable_routes(self):
        details = rag.ontology_details("Exam stress")
        self.assertTrue(details["class_paths"])
        self.assertTrue(any(link["relationship"] == "recommendsResource"
                            for link in details["links"]))

    def test_falling_behind_routes_to_academic_handbook(self):
        concern = rag.identify_concern("I am falling behind in my studies.")
        self.assertEqual(concern, rag.C.AcademicDifficulty)
        resources, route = rag.recommended_resources(concern)
        self.assertEqual(resources, [rag.C.KDUHandbook])
        self.assertEqual(route, "recommendsResource")

    def test_study_schedule_uses_general_schedule_resource(self):
        concern = rag.identify_concern("How can I make a study schedule?")
        self.assertEqual(concern, rag.C.StudyPlanning)
        resources, route = rag.recommended_resources(concern)
        self.assertEqual(resources, [rag.C.RutgersSchedule])
        self.assertEqual(route, "recommendsResource")


class ChatUITests(unittest.TestCase):
    def test_followup_and_safety_flow(self):
        response = MagicMock()
        response.json.return_value = {"models": [
            {"name": "qwen2.5:3b"}, {"name": "nomic-embed-text:latest"}]}
        collection = MagicMock()
        collection.count.return_value = 1
        passage = {"source": "WHOstressGuide.pdf", "page": 124,
                   "text": "Grounding can help manage stress.", "similarity": 0.8}
        with (patch("requests.get", return_value=response),
              patch.object(rag, "get_collection", return_value=collection),
              patch.object(rag, "retrieve", return_value=([passage], "Exam stress", [])) as retrieve,
              patch.object(rag, "generate_answer", return_value="Try grounding. [1]")):
            app = AppTest.from_file(str(BASE / "app.py"), default_timeout=30).run()
            self.assertFalse(app.exception)
            app.chat_input[0].set_value("How can I manage exam stress?").run()
            self.assertFalse(app.exception)
            app.chat_input[0].set_value("Tell me more").run()
            self.assertFalse(app.exception)
            self.assertIn("Exam stress".lower(), retrieve.call_args.args[0].lower())
            self.assertIn("Follow-up:", retrieve.call_args.args[0])
            calls = retrieve.call_count
            app.chat_input[0].set_value("I might hurt myself").run()
            self.assertFalse(app.exception)
            self.assertEqual(retrieve.call_count, calls)
            self.assertIsNone(app.session_state.get("context_question"))

    def test_vague_question_offers_choices(self):
        response = MagicMock()
        response.json.return_value = {"models": [
            {"name": "qwen2.5:3b"}, {"name": "nomic-embed-text:latest"}]}
        collection = MagicMock()
        collection.count.return_value = 1
        with patch("requests.get", return_value=response), patch.object(
                rag, "get_collection", return_value=collection):
            app = AppTest.from_file(str(BASE / "app.py"), default_timeout=30).run()
            app.chat_input[0].set_value("I need help").run()
            self.assertFalse(app.exception)
            self.assertTrue(any(b.label == "Exam stress" for b in app.button))


if __name__ == "__main__":
    unittest.main()
