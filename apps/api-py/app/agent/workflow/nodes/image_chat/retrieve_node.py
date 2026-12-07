"""Node `retrieve`: the best document chunks (the existing search, unchanged) and the best image captions."""

import logging
from dataclasses import asdict

from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.state import ImageChatState
from app.multimodal.search import search_images
from app.rag.retrieve import retrieve_relevant_chunks

logger = logging.getLogger("app.multimodal")


@plain_node
async def retrieve_node(state: ImageChatState) -> ImageChatState:
    """Two searches over two collections: the same search as `POST /chat/rag` (documents), then the caption chunks
    of the images. The image search FAILS OPEN: if nothing was ingested yet, Qdrant has no image collection or the
    search fails, the answer is written from the documents alone and the response says the image search was
    unavailable (the class of the error only, never its text)."""
    chunks = await retrieve_relevant_chunks(state["question"])
    update: ImageChatState = {"found": [asdict(chunk) for chunk in chunks]}
    try:
        captions = await search_images(state["question"])
    except Exception as exc:  # noqa: BLE001 - fail open, whatever the image side did
        logger.warning("image_search_failed error=%s", type(exc).__name__)
        return {
            **update,
            "image_found": [],
            "images": {"status": "unavailable", "reason": type(exc).__name__},
        }
    return {
        **update,
        "image_found": [asdict(chunk) for chunk in captions],
        "images": {"status": "ok" if captions else "empty"},
    }


def after_retrieve(state: ImageChatState) -> str:
    """Only when an image was found is there anything to look at; otherwise straight to the answer."""
    return "look" if state["image_found"] else "answer"
