"""Entry point of the Graph RAG chat run: tracing and the request's starting state around
`workflow/graphs/graph_chat_graph.py`, and the shape of the response.

The response is the RAG route's (`message`, `citations`, `usage`, `guardrail`) plus a `graph` object: what the
graph step did and every relation that was handed to the answer, numbered after the chunks (a relation's
`number` is the `[n]` the answer cites). A run never writes anything.
"""

from app import tracing
from app.agent.workflow.graphs.graph_chat_graph import build_graph_chat_graph
from app.agent.workflow.state import GraphChatState
from app.config import get_settings
from app.memory.turn import Turn
from app.rag.retrieve import RetrievedChunk
from app.routes.chat import ChatRequest, _citation

RECURSION_LIMIT = 20  # LangGraph's own backstop; a run takes five node visits


def build_response(final: GraphChatState) -> dict:
    """The response body: message, citations (chunks), graph (status and relations), usage, guardrail."""
    chunks = [RetrievedChunk(**item) for item in final.get("found", [])]
    first = len(chunks) + 1
    facts = [
        {
            "number": first + i,
            "subject": fact["subject"],
            "subjectType": fact["subject_type"],
            "relation": fact["relation"],
            "object": fact["object"],
            "objectType": fact["object_type"],
            "sources": fact["sources"],
        }
        for i, fact in enumerate(final.get("facts", []))
    ]
    body: dict = {
        "message": final["message"],
        "citations": [_citation(i, chunk) for i, chunk in enumerate(chunks)],
        "graph": {**final["graph"], "facts": facts},
    }
    if final.get("usage") is not None:
        body["usage"] = final["usage"]
    body["guardrail"] = final["guardrail"]
    return body


async def run(body: ChatRequest, turn: Turn | None = None) -> GraphChatState:
    """One request through the graph; the final state, not yet shaped as a response. With a memory turn the
    stored window goes before the request's own messages."""
    initial: GraphChatState = {
        "model": body.model,
        "question": body.messages[-1].content,
        "messages": [
            dict(m) for m in (turn.with_history(body.message_dicts) if turn else body.message_dicts)
        ],
    }
    attributes = {"graph.hops": get_settings().graph_hops}
    with tracing.span("graph_chat.run", "chain", attributes) as span:
        final: GraphChatState = await build_graph_chat_graph().ainvoke(
            initial, config={"recursion_limit": RECURSION_LIMIT}
        )
        span.set(
            {
                "graph.status": final["graph"]["status"],
                "graph.facts": len(final.get("facts", [])),
                "graph.model_calls": final["model_calls"],
            }
        )
        return final
