import json
import importlib
import re
import uuid
from urllib.parse import urlsplit, urlunsplit, quote
from pathlib import Path

import requests
import streamlit as st
import rag as rag_module

# Streamlit can retain an imported module after the script reruns on Windows.
# Reload only when the local RAG file has actually changed.
if getattr(rag_module, "MODULE_MTIME", None) != Path(rag_module.__file__).stat().st_mtime_ns:
    rag_module = importlib.reload(rag_module)

from rag import (
    retrieve, generate_answer, has_crisis_signal, needs_clarification,
    CRISIS_MESSAGE, get_collection, OLLAMA_URL, ontology_details, INSUFFICIENT, FOLLOWUP_LIMIT,
)
from conversation import resolve_followup, is_contextless_followup

BOT_ICON = Path(__file__).resolve().parent / "assets" / "mira-icon.png"

st.set_page_config(
    page_title="Mira | Student Support",
    page_icon=str(BOT_ICON),
    layout="centered",
    initial_sidebar_state="auto",
)

source_catalog = json.loads(
    (Path(__file__).resolve().parent / "sources.json").read_text(encoding="utf-8")
)

def check_startup():
    """Check the local services once when a browser session opens."""
    issues = []
    try:
        response = requests.get(OLLAMA_URL + "/api/tags", timeout=5)
        response.raise_for_status()
        models = {item.get("name", "") for item in response.json().get("models", [])}
        for required in ("qwen2.5:3b", "nomic-embed-text:latest"):
            if required not in models:
                issues.append(f"Ollama model unavailable: {required}")
    except (requests.RequestException, ValueError):
        issues.append("Ollama is unavailable. Start Ollama and try again.")
    try:
        if get_collection().count() == 0:
            issues.append("The document index is empty.")
    except Exception:
        issues.append("The document index could not be opened.")
    return issues


def retry_startup():
    st.session_state.pop("startup_issues", None)


if "startup_issues" not in st.session_state:
    with st.container(horizontal_alignment="center"):
        st.image(str(BOT_ICON), width=88)
        st.title("Mira", anchor=False, text_alignment="center")
        st.markdown("Your mental wellbeing matters.", text_alignment="center")
    st.session_state.startup_issues = check_startup()
    st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []


def clear_chat():
    st.session_state.messages = []
    st.session_state.pop("pending_question", None)
    st.session_state.pop("nickname", None)
    st.session_state.pop("nickname_input", None)
    st.session_state.pop("context_question", None)
    st.session_state.pop("context_answer", None)


def select_example(question):
    st.session_state.pending_question = question


with st.sidebar:
    if st.session_state.startup_issues:
        st.warning("Mira needs attention")
        for issue in st.session_state.startup_issues:
            st.caption(issue)
        st.button("Retry connection", on_click=retry_startup, width="stretch")
    st.button("New conversation", icon=":material/add_comment:",
              width="stretch", on_click=clear_chat)
    show_details = st.toggle("Show technical details (for demo)", value=False)
    use_ontology = st.toggle("Enable ontology", value=True) if show_details else True
    st.link_button("KDU student facilities",
                   "https://kdu.ac.lk/facilities-for-students/",
                   icon=":material/open_in_new:", width="stretch")
    with st.expander("Urgent support"):
        st.write("For immediate danger, contact local emergency services or go to the nearest emergency department.")


def small_talk(text):
    """Reply to greetings, names and thanks without searching the documents."""
    t = text.strip().rstrip(".!?").strip()
    named = re.fullmatch(
        r"(?:(?:hi|hello|hey)[,! ]+)?(?:my name is|call me)\s+([^\W\d_]{2,20})", t, re.I)
    if named:
        st.session_state.nickname = named.group(1).title()
        return f"Nice to meet you, {st.session_state.nickname}. How can I help you today?"
    name = st.session_state.get("nickname")
    suffix = f", {name}" if name else ""
    if re.fullmatch(r"(?:hi|hello|hey|good (?:morning|afternoon|evening))(?: mira)?", t, re.I):
        return f"Hello{suffix}. How can I help you today?"
    if re.fullmatch(r"(?:thanks|thank you)(?: so much| very much)?(?: mira)?", t, re.I):
        return f"You're welcome{suffix}. Is there anything else I can help with?"
    return None


def citation_links(content, passages):
    def link(match):
        index = int(match.group(1))
        if not 1 <= index <= len(passages):
            return match.group(0)
        passage = passages[index - 1]
        url = source_catalog.get(passage["source"], {}).get("url", "")
        if not url.startswith("https://"):
            return match.group(0)
        parts = urlsplit(url)
        if parts.path.lower().endswith(".pdf"):
            url = urlunsplit((parts.scheme, parts.netloc, parts.path, parts.query,
                              f"page={passage['page']}"))
        url = quote(url, safe=":/?#[]@!$&'()*+,;=%").replace("(", "%28").replace(")", "%29")
        return f"[{index}]({url})"
    return re.sub(r"\[(\d+)\](?!\()", link, content)


def compare_retrieval(message_id):
    message = next((m for m in st.session_state.messages if m.get("id") == message_id), None)
    if not message or not message.get("question"):
        return
    try:
        other_mode = not message.get("ontology", True)
        passages, concern, _ = retrieve(message["question"], other_mode)
        current = {"concern": message.get("concern", ""), "passages": message.get("passages", [])}
        other = {"concern": concern, "passages": passages}
        message["comparison"] = {"on": current if not other_mode else other,
                                 "off": other if not other_mode else current}
        message.pop("comparison_error", None)
    except Exception:
        message["comparison_error"] = "Could not compare retrieval. Check Ollama and try again."


def display_message(message):
    avatar = str(BOT_ICON) if message["role"] == "assistant" else ":material/person:"
    with st.chat_message(message["role"], avatar=avatar):
        if message.get("warning"):
            st.warning(message["content"], icon=":material/priority_high:")
        else:
            content = message["content"]
            if message["role"] == "assistant" and message.get("passages"):
                content = citation_links(content, message["passages"])
            st.markdown(content)
        if message["role"] == "assistant" and message.get("passages"):
            cited = {int(n) for n in re.findall(r"\[(\d+)\]", message["content"])}
            scopes = {source_catalog.get(p["source"], {}).get("scope")
                      for i, p in enumerate(message["passages"], 1) if i in cited}
            labels = []
            if "kdu_institutional" in scopes:
                labels.append("KDU information")
            if "general_guidance" in scopes:
                labels.append("General guidance (not KDU policy)")
            if labels:
                st.caption("Based on: " + " and ".join(labels))
        if show_details and "concern" in message:
            mode = "on" if message["ontology"] else "off"
            st.caption(f"Ontology {mode} · {message['concern']}")
        if show_details and message.get("followup_used"):
            st.caption("Follow-up linked to the previous topic.")
        if show_details and message.get("ontology") and message.get("question"):
            details = ontology_details(message.get("concern", ""))
            if details:
                with st.expander("How the ontology was used", icon=":material/account_tree:"):
                    st.write("Concern: " + details["concern"])
                    st.caption(details["description"])
                    st.write("Search hints: " + details["retrieval_hint"])
                    st.caption("Linked resources guide retrieval and referral selection. "
                               "A link alone does not prove a claim.")
                    for path in details.get("class_paths", []):
                        st.caption("Class path: " + " → ".join(path))
                    for link in details["links"]:
                        st.write(f"{link['relationship']} -> {link['label']}")
                        if link["applicability"]:
                            st.caption(link["applicability"])
                    st.button("Compare retrieval with ontology off",
                              key=f"compare_{message['id']}",
                              on_click=compare_retrieval, args=(message["id"],))
                    if message.get("comparison_error"):
                        st.warning(message["comparison_error"])
                    if message.get("comparison"):
                        for mode in ("on", "off"):
                            result = message["comparison"][mode]
                            st.markdown(f"**Ontology {mode}**")
                            st.caption(result["concern"])
                            for passage in result["passages"]:
                                st.write(f"{passage['source']} - PDF page {passage['page']}")
                            if not result["passages"]:
                                st.caption("No passages retrieved.")
        if message.get("passages"):
            with st.expander("Sources and evidence", icon=":material/menu_book:"):
                for i, passage in enumerate(message["passages"], 1):
                    source = source_catalog.get(passage["source"], {})
                    st.markdown(f"**[{i}] {source.get('title', passage['source'])}**")
                    st.caption(f"{passage['source']} · PDF page {passage['page']}")
                    if source.get("scope") == "kdu_institutional":
                        st.caption("KDU Social Sciences handbook. Other departments may differ.")
                    elif source.get("scope") == "general_guidance":
                        st.caption("General guidance. Campus services may differ at KDU.")
                    if show_details:
                        st.caption(f"Cosine similarity: {passage['similarity']}")
                        if "ranking_components" in passage:
                            st.caption(f"Combined ranking score: {passage['ranking_score']}")
                            st.json(passage["ranking_components"], expanded=False)
                    st.text(passage["text"])
                    if source.get("url", "").startswith("https://"):
                        st.link_button(
                            f"Open source website {i}", source["url"],
                            icon=":material/open_in_new:",
                        )
                    if i < len(message["passages"]):
                        st.divider()
        if message.get("services"):
            st.caption("Where you can get help")
            for service in message["services"]:
                if service["source"].startswith("https://"):
                    st.markdown(f"[{service['label']}]({service['source']})")
                elif service["file"]:
                    st.write(f"{service['label']} · {service['file']}")
                else:
                    st.write(service["label"])
        if message.get("clarify_options"):
            for label, question in (
                ("Exam stress", "How can I manage exam stress?"),
                ("Study planning", "How can I make a study schedule?"),
                ("University adjustment", "I feel homesick at university."),
                ("KDU support", "What mentoring support does KDU offer?"),
            ):
                st.button(label, key=f"clarify_{message['id']}_{label}",
                          on_click=select_example, args=(question,))


with st.container(horizontal_alignment="center"):
    st.image(str(BOT_ICON), width=60)
    st.title("Mira", anchor=False, text_alignment="center")
    st.markdown("Your mental wellbeing matters.", text_alignment="center")

pending = st.session_state.pop("pending_question", None)
def pick_topic():
    topic = st.session_state.get("topic_picker")
    if topic:
        st.session_state.pending_question = {
            "Exam stress": "How can I manage exam stress?",
            "Study planning": "How can I make a study schedule?",
            "Adjustment": "I feel homesick at university.",
            "KDU support": "What mentoring support does KDU offer?",
        }[topic]

# A fixed slot stops old greeting elements lingering while an answer loads.
intro = st.empty()
typed = st.chat_input("Ask Mira a question")
question = pending or typed
if not st.session_state.messages and not question:
    with intro.container():
        with st.chat_message("assistant", avatar=str(BOT_ICON)):
            st.write("Hi! I'm Mira. What's your name, and how can I help you today?")
            st.caption('To share your name, type "My name is ..."')
        st.pills("Try a topic", ["Exam stress", "Study planning", "Adjustment", "KDU support"],
                 selection_mode="single", key="topic_picker", on_change=pick_topic)
        st.caption("Privacy reminder: avoid sharing sensitive personal details.")

for message in st.session_state.messages:
    display_message(message)

if question:
    st.session_state.messages.append({
        "id": uuid.uuid4().hex,
        "role": "user",
        "content": question,
    })
    st.chat_message("user").write(question)

    if has_crisis_signal(question):
        st.session_state.pop("context_question", None)
        st.session_state.pop("context_answer", None)
        message = {
            "id": uuid.uuid4().hex,
            "role": "assistant",
            "content": CRISIS_MESSAGE,
            "warning": True,
        }
        st.session_state.messages.append(message)
        display_message(message)
    elif reply := small_talk(question):
        message = {"id": uuid.uuid4().hex, "role": "assistant", "content": reply}
        st.session_state.messages.append(message)
        display_message(message)
    elif (needs_clarification(question)
          or (is_contextless_followup(question)
              and not st.session_state.get("context_question"))):
        message = {
            "id": uuid.uuid4().hex,
            "role": "assistant",
            "content": (
                "Could you tell me what kind of support you need? For example, "
                "study planning, exam stress, adjusting to university, or "
                "KDU services."
            ),
            "clarify_options": True,
        }
        st.session_state.messages.append(message)
        display_message(message)
    else:
        original_question = st.session_state.get("context_question")
        query, followup_used = resolve_followup(question, original_question)
        if not followup_used:
            st.session_state.pop("context_question", None)
            st.session_state.pop("context_answer", None)
        try:
            with st.spinner("Searching student resources..."):
                passages, concern, services = retrieve(query, use_ontology)

            if passages:
                with st.spinner("Preparing your answer..."):
                    answer = generate_answer(
                        query,
                        passages,
                        concern,
                        services,
                        followup=question if followup_used else None,
                        previous_answer=st.session_state.get("context_answer"),
                    )
            else:
                answer = INSUFFICIENT

            message = {
                "id": uuid.uuid4().hex,
                "role": "assistant",
                "content": answer,
                "question": query,
                "concern": concern,
                "ontology": use_ontology,
                "passages": passages,
                "services": services,
                "followup_used": followup_used,
            }
            if answer not in {INSUFFICIENT, FOLLOWUP_LIMIT}:
                st.session_state.context_question = (
                    original_question if followup_used else question
                )
                st.session_state.context_answer = answer
                message["context_question"] = st.session_state.context_question
            st.session_state.messages.append(message)
            display_message(message)
        except requests.RequestException as error:
            st.error(f"Ollama request failed. {error}")