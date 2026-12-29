"""Conservative, session-local follow-up resolution for the student assistant."""
import re

FOLLOW_UP = re.compile(
    r"(?:tell me more|can you explain (?:that|more)|explain (?:that|more)|"
    r"how (?:do|can|should) i (?:do|try) (?:that|this)|"
    r"(?:can you |could you )?(?:give|show) me (?:a |an )?(?:practical )?example|"
    r"what should i (?:try|do) first|what about that)",
    re.I,
)


def resolve_followup(question, previous_question=None):
    """Return a retrieval query and whether a previous topic was used.

    Only short, explicit follow-ups inherit context. New questions remain
    independent. The caller checks crisis signals on the current input first.
    """
    current = question.strip()
    if previous_question and FOLLOW_UP.fullmatch(current.rstrip(".!?").strip()):
        return f"{previous_question} Follow-up: {current}", True
    return current, False


def is_contextless_followup(question):
    return bool(FOLLOW_UP.fullmatch(question.strip().rstrip(".!?").strip()))
