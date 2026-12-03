"""Node `guard`: guard the question first; from here on a model sees only the cleaned text."""

from app.agent.nodes.common import finding_dict
from app.agent.nodes.markers import plain_node
from app.agent.state import MultiState
from app.guardrails.llm_guard import guard_input


@plain_node
async def guard(state: MultiState) -> MultiState:
    """Guard the question first; from here on a model sees only the cleaned text."""
    finding = await guard_input(state["question"])
    messages = [*state["messages"][:-1], {"role": "user", "content": finding.neutralized_text}]
    return {
        "question_finding": finding_dict(finding),
        "messages": messages,
        "conversation": list(messages),
        "findings": [],
        "found": [],
        "used": [],
        "searched": [],
        "rounds": 0,
        "model_calls": 0,
    }


def by_strategy(state: MultiState) -> str:
    return {"route": "router", "all": "plan_all", "agent": "agent_turn"}[state["strategy"]]
