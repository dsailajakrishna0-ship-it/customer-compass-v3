"""Node `human_approval`: the gate. The run stops here (saved to Postgres) until the user answers."""

import time

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END
from langgraph.types import interrupt

from app.agent.workflow.nodes.common import finding_from
from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.state import AgentState


@plain_node
async def human_approval_node(state: AgentState, config: RunnableConfig) -> AgentState:
    """The gate. The run stops here and is saved to Postgres; nothing is written. It continues only
    when /agent/confirm resumes it with the user's answer ({"confirm": true or false})."""
    note = finding_from(state["output_findings"]["note"])
    ctx = config["configurable"].get("ctx")
    if ctx is not None:  # absent when the run is resumed later: the first request already traced it
        ctx.trace.record(
            "gate",
            "awaiting_user_confirmation",
            "task not created",
            f"proposed: {note.neutralized_text}",
            time.monotonic(),
        )
    answer = interrupt({"proposedNote": note.neutralized_text})
    return {"approved": bool(answer.get("confirm"))}


def after_approval(state: AgentState) -> str:
    return "write" if state.get("approved") else END
