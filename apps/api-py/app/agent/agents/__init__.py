"""The agents: one file per agent, named after its role. See docs/agents-and-nodes.md.

Everything an agent module defines is re-exported here, so `from app.agent import agents` gives
`agents.run_analyst`, `agents.Recommendation`, `agents.LlmCall` and so on.
"""

from app.agent.agents.analyst import (
    ANALYST_SYSTEM_PROMPT,
    Recommendation,
    parse_recommendation,
    run_analyst,
    unknown_citations,
)
from app.agent.agents.answerer import (
    ANSWERER_SYSTEM_PROMPT,
    CITATION,
    NOT_FOUND_ANSWER,
    Answer,
    ground_answer,
    run_answerer,
)
from app.agent.agents.common import (
    EVIDENCE_LABEL,
    TASK_NOTE_MAX_CHARS,
    AgentRole,
    LlmCall,
    labels_in,
    parse_json_object,
)
from app.agent.agents.reviewer import (
    REVIEWER_SYSTEM_PROMPT,
    Review,
    parse_review,
    run_reviewer,
)
from app.agent.agents.supervisor import (
    MAX_QUERY_CHARS,
    SUPERVISOR_SYSTEM_PROMPT,
    Proposal,
    clean_query,
    parse_proposal,
    run_supervisor,
)
from app.agent.agents.task_drafter import (
    DRAFTER_SYSTEM_PROMPT,
    clean_task_note,
    run_task_drafter,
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
    "run_analyst",
    "run_answerer",
    "run_reviewer",
    "run_supervisor",
    "run_task_drafter",
    "unknown_citations",
]
