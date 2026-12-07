"""POST /api/v1/chat/graph: a question answered from the best chunks AND the relations around them (a Python-edition
extension, E7, ADR 0049; not part of the API contract shared with the Java edition).

Off by default (`GRAPH_RAG=off`): the route answers 409 and says how to turn it on, and nothing else in the app
changes. On, it runs the LangGraph graph `app/agent/workflow/graphs/graph_chat_graph.py`: the same Qdrant search
as `/chat/rag`, then a read-only look in Neo4j at what those chunks mention, then one answer over both. If Neo4j
(or the optional packages) is unavailable the answer is written from the chunks alone and the `graph` field says
`unavailable`. The request body is the RAG route's.
"""

import logging

from fastapi import APIRouter, HTTPException

from app.agent.workflow.runs.graph_chat_run import build_response, run
from app.config import get_settings
from app.memory.turn import begin as begin_turn
from app.routes.chat import ChatRequest

router = APIRouter(prefix="/chat/graph", tags=["chat"])
logger = logging.getLogger("app.routes.graph_chat")

OFF_MESSAGE = (
    "Graph RAG is off. Set GRAPH_RAG=on, install evals/requirements-graph-rag.txt, start Neo4j "
    "(`docker compose --profile graph up -d neo4j`) and run `just graph-ingest`."
)


@router.post("")
async def graph_chat(body: ChatRequest):
    """Answers from document chunks plus the graph relations around the things they mention."""
    if get_settings().graph_rag != "on":
        raise HTTPException(status_code=409, detail=OFF_MESSAGE)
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
            status_code=503, detail=str(exc) or "Could not answer with the graph."
        ) from exc
