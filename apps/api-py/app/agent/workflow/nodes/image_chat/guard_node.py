"""Node `guard`: guard the question first; from here on a model sees only the cleaned text."""

from app.agent.workflow.nodes.common import finding_dict
from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.state import ImageChatState
from app.guardrails.llm_guard import guard_input


@plain_node
async def guard_node(state: ImageChatState) -> ImageChatState:
    """Guard the question first. Retrieval still uses the original text (redacting it would hurt the
    embedding); only what reaches a model (the vision model included) is the cleaned text."""
    finding = await guard_input(state["question"])
    messages = [*state["messages"][:-1], {"role": "user", "content": finding.neutralized_text}]
    return {
        "question_finding": finding_dict(finding),
        "messages": messages,
        "found": [],
        "image_found": [],
        "images": {"status": "skipped"},
        "readings": [],
        "look": {"status": "skipped"},
        "findings": [],
        "model_calls": 0,
    }
