"""Helpers the Graph RAG chat nodes share (not nodes themselves)."""

from app.agent.workflow.nodes.common import finding_from
from app.agent.workflow.state import GraphChatState
from app.guardrails.prompt_guard import build_report

ENDPOINT = "chat/graph"
NOTHING_FOUND = "I could not find any ingested documents relevant to that question."


def report_of(state: GraphChatState):
    return build_report(
        (finding_from(state["question_finding"]), "user_input"),
        *[(finding_from(f), f["location"]) for f in state.get("findings", [])],
    )
