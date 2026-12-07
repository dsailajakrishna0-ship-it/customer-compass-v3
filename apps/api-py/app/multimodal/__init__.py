"""Multimodal RAG (E8, ADR 0050): an optional layer that lets the document search find and read IMAGES.

A text index cannot hold a bar chart, an org diagram, a screenshot or a scanned invoice. This package gives the
search a second kind of source: a vision model describes each image once, at ingestion, and the description (a
"caption") goes through the code the documents already use: chunk, embed, store in Qdrant. At question time the
best captions are found like any chunk, and, only for the best one or two images, a vision model looks at the
picture again with the question, because a caption written for every question cannot hold every number.

The work is done by framework parts, not by code of ours:

- `langchain_openai.ChatOpenAI` sends a message with text and image content blocks to a vision model on OpenRouter;
- LangChain's runnables (`prompt | model | parser`, `.with_fallbacks([...])`) give the model chain (`vision.py`);
- the question flow is a LangGraph graph (`app/agent/workflow/graphs/image_chat_graph.py`).

What stays ours is small: the file and size rules (`images.py`), the prompts (`vision.py`), the ingestion batch
(`ingest.py`) and the rule that a caption and a reading are model output about an untrusted picture, so they are
scanned, neutralized and wrapped like any retrieved text. The package is an optional install
(`evals/requirements-multimodal-rag.txt`), so it is imported through `require()`, which says what to install instead
of failing with a bare ImportError.
"""

from __future__ import annotations

import importlib
from types import ModuleType

INSTALL_HINT = (
    "Multimodal RAG needs the optional package: run the API with "
    "`uv run --with-requirements evals/requirements-multimodal-rag.txt ...` "
    "(or `pip install -r evals/requirements-multimodal-rag.txt`)."
)

COLLECTION_SUFFIX = (
    "images"  # the captions live in `<QDRANT_COLLECTION>_images`, a collection of their own
)
DOC_TYPE = "image"  # the `doc_type` of a caption chunk


def require(module: str) -> ModuleType:
    """Imports an optional Multimodal RAG package, or raises one clear error saying how to install it."""
    try:
        return importlib.import_module(module)
    except ImportError as exc:
        raise RuntimeError(f"{INSTALL_HINT} (missing: {module})") from exc
