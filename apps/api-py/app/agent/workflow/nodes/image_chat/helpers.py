"""Helpers the Multimodal RAG chat nodes share (not nodes themselves)."""

from app.agent.workflow.nodes.common import finding_from
from app.agent.workflow.state import ImageChatState
from app.guardrails.prompt_guard import build_report

ENDPOINT = "chat/images"
NOTHING_FOUND = "I could not find any ingested documents or images relevant to that question."


def report_of(state: ImageChatState):
    return build_report(
        (finding_from(state["question_finding"]), "user_input"),
        *[(finding_from(f), f["location"]) for f in state.get("findings", [])],
    )
