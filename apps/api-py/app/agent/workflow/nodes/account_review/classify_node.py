"""Node `classify`: guard the request and find which CRM company it is about."""

import time

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END

from app.agent.workflow.nodes.common import ctx_of, finding_dict
from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.state import AgentState
from app.chat.router import find_mentioned_company
from app.crm.queries import list_companies
from app.guardrails.llm_guard import guard_input


@plain_node
async def classify_node(state: AgentState, config: RunnableConfig) -> AgentState:
    """Guard the request and find which CRM company it is about."""
    ctx = ctx_of(config)
    started = time.monotonic()
    question_finding = await guard_input(state["message"])
    companies = await list_companies()
    company = find_mentioned_company(question_finding.neutralized_text, companies)
    ctx.trace.record(
        "code",
        "identify_company",
        state["message"],
        company.name if company else "no company found",
        started,
        status="ok" if company else "error",
    )
    return {
        "question_finding": finding_dict(question_finding),
        "company": {"id": company.id, "name": company.name} if company else None,
        "company_names": [c.name for c in companies],
        "status": "completed" if company else "company_not_found",
    }


def after_classify(state: AgentState) -> str:
    return "evidence" if state["company"] else END
