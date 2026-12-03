"""Node `finish`: strategy `agent`, scan the answer and build the guardrail field."""

from app.agent.nodes.markers import plain_node
from app.agent.nodes.multi_chat.helpers import ENDPOINT, report_of
from app.agent.state import MultiState
from app.routes.chat import _finalize


@plain_node
async def finish(state: MultiState) -> MultiState:
    """`agent`: scan the answer, audit every detection of the run, build the guardrail field."""
    message, guardrail = await _finalize(ENDPOINT, report_of(state), state["last_content"])
    return {
        "message": message,
        "guardrail": guardrail,
        "routing": {
            "strategy": "agent",
            "searched": state["searched"],
            "toolsUsed": state["used"],
        },
    }
