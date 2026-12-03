"""The agents: one file per agent, named after its role. See docs/agents-and-nodes.md.

Everything an agent module defines is re-exported here, so `from app.agent import agents` gives
`agents.run_analyst_agent`, `agents.Recommendation`, `agents.LlmCall` and so on.
"""

from app.agent.agents.analyst_agent import (
    ANALYST_SYSTEM_PROMPT,
    Recommendation,
    parse_recommendation,
    run_analyst_agent,
    unknown_citations,
)
from app.agent.agents.answerer_agent import (
    ANSWERER_SYSTEM_PROMPT,
    CITATION,
    NOT_FOUND_ANSWER,
    Answer,
    ground_answer,
    run_answerer_agent,
)
from app.agent.agents.common import (
    EVIDENCE_LABEL,
    TASK_NOTE_MAX_CHARS,
    AgentRole,
    LlmCall,
    labels_in,
    parse_json_object,
)
from app.agent.agents.reviewer_agent import (
    REVIEWER_SYSTEM_PROMPT,
    Review,
    parse_review,
    run_reviewer_agent,
)
from app.agent.agents.supervisor_agent import (
    MAX_QUERY_CHARS,
    SUPERVISOR_SYSTEM_PROMPT,
    Proposal,
    clean_query,
    parse_proposal,
    run_supervisor_agent,
)
from app.agent.agents.task_drafter_agent import (
    DRAFTER_SYSTEM_PROMPT,
    clean_task_note,
    run_task_drafter_agent,
)

__all__ = [
    "ANALYST_SYSTEM_PROMPT",
    "ANSWERER_SYSTEM_PROMPT",
    "CITATION",
    "DRAFTER_SYSTEM_PROMPT",
    "EVIDENCE_LABEL",
    "MAX_QUERY_CHARS",
    "NOT_FOUND_ANSWER",
    "REVIEWER_SYSTEM_PROMPT",
    "SUPERVISOR_SYSTEM_PROMPT",
    "TASK_NOTE_MAX_CHARS",
    "AgentRole",
    "Answer",
    "LlmCall",
    "Proposal",
    "Recommendation",
    "Review",
    "clean_query",
    "clean_task_note",
    "ground_answer",
    "labels_in",
    "parse_json_object",
    "parse_proposal",
    "parse_recommendation",
    "parse_review",
    "run_analyst_agent",
    "run_answerer_agent",
    "run_reviewer_agent",
    "run_supervisor_agent",
    "run_task_drafter_agent",
    "unknown_citations",
]
