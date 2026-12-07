"""Searching the captions: the ordinary retrieval code, run inside the image collection.

There is no second search implementation. `retrieve_relevant_chunks` (dense or hybrid, the similarity floor, the
optional reranker) runs inside `using_collection(...)`, so a search over images behaves exactly like a search over
documents, and can only see its own collection (the mechanism of the extra knowledge bases, ADR 0029).
"""

from __future__ import annotations

from app.config import get_settings
from app.multimodal.ingest import INGEST_HINT, image_collection
from app.rag.qdrant_store import using_collection
from app.rag.retrieve import RetrievedChunk, retrieve_relevant_chunks


async def search_images(question: str) -> list[RetrievedChunk]:
    """The best caption chunks for the question, at most `IMAGE_HITS`. Raises when the collection does not exist
    (nothing ingested yet) or Qdrant cannot be reached; the caller fails open."""
    with using_collection(image_collection(), INGEST_HINT):
        return await retrieve_relevant_chunks(question, top_k=get_settings().image_hits)
