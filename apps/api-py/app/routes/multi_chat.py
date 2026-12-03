"""POST /api/v1/chat/multi: a question answered from more than one knowledge base (a Python-edition
extension, E1.2, ADR 0030; not part of the API contract shared with the Java edition).

Three ways to decide where to look, chosen with `"strategy"`:

- `route` (default): a router model reads each knowledge base's description and picks which to search;
- `all`: search every knowledge base and merge the results by rank (then the optional reranker);
- `agent`: the model gets a `search_knowledge_base` tool and chooses where, and how often, to search.

All three are one LangGraph graph (`app/agent/workflow/graphs/multi_chat_graph.py`, nodes in `app/agent/workflow/nodes/multi_chat/`), because the Python edition's agent engine is
LangGraph (ADR 0018) and the shape of the three strategies is the point of the extension: a conditional
edge picks the strategy, a second one the router's verdict, and the agent's tool loop is a visible cycle
(`agent_turn` -> `run_tools` -> `agent_turn`), not a `while` hiding in a function. The nodes are plain
async functions over plain-data state, as in the account agent.

The answer, citations (each says which knowledge base it came from), guard and usage footer are the RAG
route's; `routing` says what was searched and why. The prompt-injection guard covers the question, every
chunk and every tool result (scanned, redacted, wrapped as untrusted) and the answer, with audit events
under the endpoint `chat/multi`. Retrieval uses the original question; only what reaches a model is cleaned.
"""

import json
import logging
from typing import Literal

from fastapi import APIRouter, HTTPException

from app import tracing
from app.agent.agents.knowledge_agent import MAX_CALLS_PER_REPLY, MAX_TOOL_ITERATIONS
from app.agent.workflow.graphs.multi_chat_graph import build_multi_chat_graph
from app.agent.workflow.nodes.multi_chat.helpers import (
    ENDPOINT,
    NOTHING_FOUND,
    answer_hints,
    kb_chunk,
)
from app.agent.workflow.state import MultiState
from app.memory.turn import Turn
from app.memory.turn import begin as begin_turn
from app.routes.chat import ChatRequest, _citation

router = APIRouter(prefix="/chat/multi", tags=["chat"])
logger = logging.getLogger("app.routes.multi_chat")

RECURSION_LIMIT = 40  # LangGraph's own backstop; a run takes at most about 14 node visits

__all__ = [
    "ENDPOINT",
    "MAX_CALLS_PER_REPLY",
    "MAX_TOOL_ITERATIONS",
    "NOTHING_FOUND",
    "MultiChatRequest",
    "answer_hints",
    "build_multi_chat_graph",
    "build_response",
    "multi_chat",
    "router",
    "run",
]


class MultiChatRequest(ChatRequest):
    """The usual chat body plus the strategy. An unknown value is FastAPI's own 422 (`literal_error`)."""

    strategy: Literal["route", "all", "agent"] = "route"


# ------------------------------------------------------------------------------------ the route


def build_response(final: MultiState) -> dict:
    """The response body: message, citations, routing, usage (when a model answered), guardrail."""
    found = [kb_chunk(item) for item in final.get("found", [])]
    citations = [
        {**_citation(i, c.chunk), "knowledgeBase": c.knowledge_base} for i, c in enumerate(found)
    ]
    routing = {**final["routing"], "modelCalls": final["model_calls"]}
    body: dict = {"message": final["message"], "citations": citations, "routing": routing}
    if final.get("usage") is not None:
        body["usage"] = final["usage"]
    body["guardrail"] = final["guardrail"]
    return body


async def run(body: MultiChatRequest, turn: Turn | None = None) -> MultiState:
    """One request through the graph; the final state, not yet shaped as a response. With a memory turn
    the stored window goes before the request's own messages."""
    initial: MultiState = {
        "strategy": body.strategy,
        "model": body.model,
        "question": body.messages[-1].content,
        "messages": [
            dict(m) for m in (turn.with_history(body.message_dicts) if turn else body.message_dicts)
        ],
    }
    with tracing.span("multi_chat.run", "chain", {"multi.strategy": body.strategy}) as span:
        final: MultiState = await build_multi_chat_graph().ainvoke(
            initial, config={"recursion_limit": RECURSION_LIMIT}
        )
        span.set(
            {
                "multi.searched": json.dumps(final["routing"]["searched"]),
                "multi.model_calls": final["model_calls"],
            }
        )
        return final


@router.post("")
async def multi_chat(body: MultiChatRequest):
    """Answers from several knowledge bases; `strategy` decides where to look (see the module notes)."""
    turn = await begin_turn(body.conversation_id)  # 404 before any model runs
    try:
        final = await run(body, turn)
        return await turn.finish(
            build_response(final), final["question_finding"]["neutralized_text"]
        )
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001 - a clear 503, like the other chat routes
        raise HTTPException(
            status_code=503, detail=str(exc) or "Could not answer across the knowledge bases."
        ) from exc
