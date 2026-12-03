"""The account follow-up graph, "Account Follow-up Recommender" (Stage 3.2a/3.2b), declared in one place.

    classify -> evidence -> documents -> analyze <-> review -> draft -> human_approval -> write

Each box is a node: an async function in `app/agent/workflow/nodes/account_review/<name>_node.py`, marked
`@plain_node` or `@agent_node(...)`. The edges, including the one loop (review can send analyze back once),
are declared below, so the shape of the agent is visible here instead of inside a `while`.

The NAME STRINGS ("classify", "evidence", "human_approval", ...) are not Python names: they are stored in
the Postgres checkpoints of paused runs, shown in traces and used by tests. Never rename one; only the
functions (`classify`, ...) may change. See docs/agents-and-nodes.md.

Part 1 ends at `draft` and has no checkpointer; part 2 is the gate and the write, saved under a thread id
derived from the drafted note (ADR 0018, amended in 3.2b).
"""

from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from app.agent.workflow.nodes.account_review.analyze_node import analyze_node
from app.agent.workflow.nodes.account_review.classify_node import after_classify, classify_node
from app.agent.workflow.nodes.account_review.draft_node import draft_node
from app.agent.workflow.nodes.account_review.gather_evidence_node import gather_evidence_node
from app.agent.workflow.nodes.account_review.human_approval_node import (
    after_approval,
    human_approval_node,
)
from app.agent.workflow.nodes.account_review.prepare_revision_node import prepare_revision_node
from app.agent.workflow.nodes.account_review.review_node import after_review, review_node
from app.agent.workflow.nodes.account_review.search_documents_node import search_documents_node
from app.agent.workflow.nodes.account_review.write_node import write_node
from app.agent.workflow.state import AgentState

# graph node name (persisted: do not rename) -> the function that runs it
NODES: dict[str, Any] = {
    "classify": classify_node,
    "evidence": gather_evidence_node,
    "documents": search_documents_node,
    "analyze": analyze_node,
    "review": review_node,
    "prepare_revision": prepare_revision_node,
    "draft": draft_node,
}
APPROVAL_NODES: dict[str, Any] = {
    "human_approval": human_approval_node,
    "write": write_node,
}


def build_account_review_graph():
    """Part 1 of the agent: from the question to a drafted note. It holds no per-run state, so it is
    compiled once. It has no checkpointer: the run is only worth saving once it reaches the gate."""
    graph = StateGraph(AgentState)
    for name, node in NODES.items():
        graph.add_node(name, node)

    graph.add_edge(START, "classify")
    graph.add_conditional_edges("classify", after_classify, ["evidence", END])
    graph.add_edge("evidence", "documents")
    graph.add_edge("documents", "analyze")
    graph.add_edge("analyze", "review")
    graph.add_conditional_edges(
        "review", after_review, {"draft": "draft", "revise": "prepare_revision"}
    )
    graph.add_edge("prepare_revision", "analyze")
    graph.add_edge("draft", END)
    return graph.compile()


def build_approval_graph(checkpointer: BaseCheckpointSaver | None = None):
    """Part 2: the gate and the write. It starts from part 1's finished state, stops at
    `human_approval` and is saved under a thread id that /agent/confirm can derive again.

    It is a second small graph because the thread id comes from the drafted note, which does not
    exist until part 1 has run (ADR 0018, amended in 3.2b)."""
    graph = StateGraph(AgentState)
    for name, node in APPROVAL_NODES.items():
        graph.add_node(name, node)
    graph.add_edge(START, "human_approval")
    graph.add_conditional_edges("human_approval", after_approval, ["write", END])
    graph.add_edge("write", END)
    return graph.compile(checkpointer=checkpointer)
