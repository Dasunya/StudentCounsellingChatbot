"""Conservative citation checks for locally generated answers.

Lexical overlap is a screening heuristic, not a test of factual entailment.
"""
import re

CITATION = re.compile(r"\[(\d+)\]")
STOP = set("""
the and for that this with from your you are can could should would will have
has had was were its into about than then they their them these those how
what when where who why also some more most very just may might our all
each use using such make help helps being been not but out
""".split())


def content_words(text):
    words = re.findall(r"[a-z]+|\d+", text.casefold())
    def stem(word):
        if word.endswith("ies") and len(word) > 5:
            return word[:-3] + "y"
        if word.endswith("ing") and len(word) > 6:
            word = word[:-3]
        elif word.endswith("s") and len(word) > 4:
            word = word[:-1]
        return word[:-1] if word.endswith("e") and len(word) > 4 else word
    return {stem(w) for w in words if w not in STOP and len(w) >= 3}


def citation_issues(answer, passages):
    """Flag uncited statements, bad references and weak lexical support."""
    issues = []
    if re.search(r"\[\d+\s*[-–,]\s*\d+\]", answer):
        issues.append("ambiguous citation range")
    allowed = set(range(1, len(passages) + 1))
    for line in answer.splitlines():
        line = re.sub(r"^\s*(?:[-*•]\s+|\d+[.)]\s+)", "", line).strip()
        if not line:
            continue
        # Short section headings carry no factual statement.
        if not CITATION.search(line) and len(line) <= 100 and (
            line.endswith(":") or line in {
                "Relevant guidance from the available sources",
                "Suggested study-planning steps",
            }
        ):
            continue
        sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z])", line)
        for sentence in sentences:
            ids = {int(n) for n in CITATION.findall(sentence)}
            if not ids or not ids <= allowed:
                issues.append("missing or invalid citation")
                continue
            claim = CITATION.sub("", sentence)
            evidence = " ".join(passages[i - 1]["text"] for i in ids)
            words = content_words(claim)
            shared = words & content_words(evidence)
            if len(shared) < 2 or len(shared) / max(1, len(words)) < 0.45:
                issues.append("weak passage overlap")
            numbers = set(re.findall(r"\b\d+\b", claim))
            if not numbers <= set(re.findall(r"\b\d+\b", evidence)):
                issues.append("unsupported number")
    return list(dict.fromkeys(issues))
