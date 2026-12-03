"""Node `write`: the only node that changes anything, after the user approved."""

from app.agent.nodes.common import company_of, finding_from
from app.agent.nodes.markers import plain_node
from app.agent.state import AgentState
from app.mcp.tools import create_followup_task_tool


@plain_node
async def write(state: AgentState) -> AgentState:
    """The only node that changes anything: creates the task the user approved."""
    company = company_of(state)["name"]
    note = finding_from(state["output_findings"]["note"]).neutralized_text
    return {"result": await create_followup_task_tool(company, note, confirm=True)}
