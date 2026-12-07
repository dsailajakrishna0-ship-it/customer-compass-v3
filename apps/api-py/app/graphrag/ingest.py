"""Graph ingestion: the same chunks as the Qdrant index, read into a Neo4j graph (`just graph-ingest`).

    documents -> the same chunks as `app.rag.ingest` -> `LLMGraphTransformer` -> `Neo4jGraph.add_graph_documents`

Like the vector ingestion it has a read-only phase first (every chunk is read by the model, in memory) and a
replace phase after it (the old graph is cleared and the new one written), so a run that fails halfway leaves the
previous graph as it was, and running it again never duplicates. Each chunk is also written as a `Document` node
whose id is `<file>#<chunk number>` (`schema.chunk_key`): that is how a chunk found by Qdrant finds its place in
the graph, and how a relation says which chunks state it (`MENTIONS`).

A chunk the model fails on (bad JSON, a timeout) is skipped and counted, not fatal: free-tier models are
unreliable at structured output, and the summary says how many chunks produced nothing.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.graphrag import require
from app.graphrag.schema import chunk_key
from app.graphrag.store import clear_graph, counts, get_graph
from app.rag.ingest import _load_documents, chunk_segments

logger = logging.getLogger("app.graphrag.ingest")


@dataclass
class GraphIngestSummary:
    documents: int
    chunks: int
    failed_chunks: int  # chunks the model could not be read into a graph for
    entities: int  # extracted nodes now in the graph
    relations: int  # relationships between extracted nodes now in the graph


def chunk_documents() -> list[Any]:
    """Every chunk of every sample document as a LangChain `Document`, with the id the graph uses for it. The
    document's title and company go in front of the text, so a model can tell who "she" is."""
    schema_document = require("langchain_core.documents").Document
    chunks = []
    for doc in _load_documents():
        for _segment, chunk in chunk_segments(doc.segments):
            header = f"{doc.title}" + (
                f" (company: {doc.company_name})" if doc.company_name else ""
            )
            chunks.append(
                schema_document(
                    page_content=f"{header}\n\n{chunk.content}",
                    metadata={
                        "id": chunk_key(doc.source_path, chunk.index),
                        "title": doc.title,
                        "source_path": doc.source_path,
                        "company": doc.company_name or "",
                    },
                )
            )
    return chunks


def extract_chunks(
    chunks: list[Any], transformer: Any, on_progress: Callable[[int, int], None] | None = None
) -> tuple[list[Any], int]:
    """Reads every chunk into a `GraphDocument`, one at a time (free-tier rate limits). Returns the graph
    documents and how many chunks failed."""
    graph_documents: list[Any] = []
    failed = 0
    for number, chunk in enumerate(chunks, start=1):
        try:
            graph_documents.extend(transformer.convert_to_graph_documents([chunk]))
        except Exception as exc:  # noqa: BLE001 - one bad model reply must not stop the batch
            failed += 1
            logger.warning(
                "graph_extract_failed chunk=%s error=%s", chunk.metadata["id"], type(exc).__name__
            )
        if on_progress:
            on_progress(number, len(chunks))
    return graph_documents, failed


def ingest_graph(
    transformer: Any, graph: Any | None = None, chunks: list[Any] | None = None
) -> GraphIngestSummary:
    """Replaces the graph with one read from the chunks. Raises when every chunk failed (nothing is cleared)."""
    graph = graph if graph is not None else get_graph()
    chunks = chunks if chunks is not None else chunk_documents()
    graph_documents, failed = extract_chunks(
        chunks, transformer, on_progress=lambda n, total: _progress(n, total)
    )
    if chunks and failed == len(chunks):
        raise RuntimeError(
            "The model could not be read into a graph for any chunk, so the existing graph was left "
            "as it was. Check OPENROUTER_API_KEY and GRAPH_EXTRACT_MODEL (a larger model follows the "
            "JSON format better)."
        )
    clear_graph(graph)
    # `include_source` writes each chunk as a Document node and links it to what it mentions;
    # `baseEntityLabel` gives the extracted nodes a shared, indexed label that the queries use
    graph.add_graph_documents(graph_documents, include_source=True, baseEntityLabel=True)
    found = counts(graph)
    return GraphIngestSummary(
        documents=len({c.metadata["source_path"] for c in chunks}),
        chunks=len(chunks),
        failed_chunks=failed,
        entities=found["entities"],
        relations=found["relations"],
    )


def _progress(number: int, total: int) -> None:
    if number % 10 == 0 or number == total:
        print(f"  read {number}/{total} chunks", file=sys.stderr, flush=True)


def main() -> int:
    from app.graphrag.extract import build_transformer, extraction_model_name

    print(f"Reading the sample documents into the graph with {extraction_model_name()} ...")
    summary = ingest_graph(build_transformer())
    print(
        f"Graph written: {summary.entities} nodes and {summary.relations} relations from "
        f"{summary.chunks} chunks of {summary.documents} documents "
        f"({summary.failed_chunks} chunks could not be read)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
