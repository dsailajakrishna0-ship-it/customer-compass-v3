"""POST /api/v1/chat/images: a question answered from document chunks AND pictures (a Python-edition extension, E8,
ADR 0050; not part of the API contract shared with the Java edition).

Off by default (`MULTIMODAL_RAG=off`): the route answers 409 and says how to turn it on, and nothing else in the app
changes. On, it runs the LangGraph graph `app/agent/workflow/graphs/image_chat_graph.py`: the same Qdrant search as
`/chat/rag`, plus a search over the captions of the ingested images, a look at the best pictures by a vision model, and
one answer over all of it. If the image side is unavailable (no key, nothing ingested, the optional package missing)
the answer is written from the documents alone and the `images` field says so. The request body is the RAG route's.
"""

import logging

from fastapi import APIRouter, HTTPException

from app.agent.workflow.runs.image_chat_run import build_response, run
from app.config import get_settings
from app.memory.turn import begin as begin_turn
from app.routes.chat import ChatRequest

router = APIRouter(prefix="/chat/images", tags=["chat"])
logger = logging.getLogger("app.routes.image_chat")

OFF_MESSAGE = (
    "Multimodal RAG is off. Set MULTIMODAL_RAG=on, install evals/requirements-multimodal-rag.txt, set "
    "OPENROUTER_API_KEY and run `just image-ingest`."
)


@router.post("")
async def image_chat(body: ChatRequest):
    """Answers from document chunks plus the images (charts, diagrams, screenshots, scanned PDFs) that match."""
    if get_settings().multimodal_rag != "on":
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
            status_code=503, detail=str(exc) or "Could not answer with the images."
        ) from exc
