import unittest
from unittest.mock import MagicMock, patch

from citations import citation_issues
import rag


class CitationTests(unittest.TestCase):
    def setUp(self):
        self.passages = [
            {"text": "Notice your thoughts and feelings when stress rises. Press your feet into the floor and breathe slowly.",
             "source": "guide.pdf", "page": 2},
            {"text": "Use a monthly calendar to schedule study sessions.",
             "source": "study.pdf", "page": 4},
        ]

    def test_supported_sentences(self):
        self.assertEqual(citation_issues(
            "Notice your thoughts and feelings. [1]\n"
            "Use a monthly calendar to schedule study sessions. [2]", self.passages), [])

    def test_uncited_step_is_flagged(self):
        issues = citation_issues("Notice your thoughts and feelings. [1]\n"
                                 "Review all your notes every evening.", self.passages)
        self.assertIn("missing or invalid citation", issues)

    def test_wrong_passage_and_invented_number_are_flagged(self):
        issues = citation_issues("Use a monthly calendar for 90 study sessions. [1]", self.passages)
        self.assertIn("weak passage overlap", issues)
        self.assertIn("unsupported number", issues)

    def test_invalid_and_ambiguous_references(self):
        self.assertIn("missing or invalid citation", citation_issues("Notice your thoughts. [9]", self.passages))
        self.assertIn("ambiguous citation range", citation_issues("Notice your thoughts. [1-2]", self.passages))

    def test_generated_uncited_claim_uses_sourced_fallback(self):
        response = MagicMock()
        response.json.return_value = {"message": {}}
        # The model's uncited second line must not reach the student.
        response.json.return_value["message"]["content"] = (
            "Notice your thoughts and feelings. [1]\nYour exam result will improve by 90 percent."
        )
        with patch("rag.requests.post", return_value=response):
            answer = rag._generate_answer("How can I cope with stress?", self.passages)
        self.assertNotIn("90 percent", answer)
        self.assertIn("[1]", answer)

    def test_external_campus_contact_uses_contact_free_fallback(self):
        passage = {
            "text": (
                "MSU Student Counseling Services 662-325-2091 provides support. "
                "Grounding exercises can help reduce stress before an exam."
            ),
            "source": "msstate_test_anxiety.pdf",
            "page": 3,
        }
        response = MagicMock()
        response.json.return_value = {
            "message": {
                "content": "Call MSU Student Counseling Services at 662-325-2091. [1]"
            }
        }
        with patch("rag.requests.post", return_value=response):
            answer = rag._generate_answer(
                "How can I manage exam stress?", [passage]
            )
        self.assertNotIn("662-325-2091", answer)
        self.assertNotIn("MSU Student Counseling Services", answer)
        self.assertIn("Grounding exercises", answer)

    def test_dangling_list_number_is_removed(self):
        passage = {
            "text": (
                "During the exam, focus on the exam, not the grade. "
                "Organize your time and start with easier questions."
            ),
            "source": "cpp_test_anxiety.pdf",
            "page": 1,
        }
        response = MagicMock()
        response.json.return_value = {
            "message": {
                "content": "During the exam, focus on the exam, not the grade. 6. [1]"
            }
        }
        with patch("rag.requests.post", return_value=response):
            answer = rag._generate_answer(
                "How can I manage exam stress?", [passage]
            )
        self.assertIn("During the exam, focus on the exam, not the grade.", answer)
        self.assertNotRegex(answer, r"\.\s+6\.")

    def test_extractive_fallback_splits_numbered_source_sentences(self):
        passage = {
            "text": (
                "5. During the exam, focus on the exam, not the grade. "
                "6. Change how you view the exam. It is only a test."
            ),
            "source": "cpp_test_anxiety.pdf",
            "page": 1,
        }
        answer = rag.extractive_answer(
            "How can I manage exam stress?", [passage], "Exam stress"
        )
        self.assertIn("focus on the exam, not the grade", answer)
        self.assertNotRegex(answer, r"\b[56]\.")

    def test_pdf_heading_is_formatted(self):
        self.assertEqual(rag.format_excerpt(
            "Tool 1: GROUNDING GROUND YOURSELF by noticing your thoughts."
        ), "Ground yourself by noticing your thoughts.")

    def test_schedule_starts_with_calendar(self):
        passages = [{"text": "When unexpected events arise, plan another time in the week "
                     "to make up the missed studying. Utilize a monthly calendar."}]
        answer = rag.schedule_fallback(passages)
        self.assertLess(answer.index("monthly calendar"), answer.index("unexpected events"))

    def test_university_adjustment_is_not_treated_as_general_stress(self):
        self.assertEqual(rag.question_intent("How can I adjust to university life?"), "adjustment")
        self.assertEqual(rag.question_intent("How can I settle into college?"), "adjustment")


if __name__ == "__main__":
    unittest.main()
