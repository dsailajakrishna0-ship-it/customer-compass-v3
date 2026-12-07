"""Graph RAG (E7, ADR 0049): an optional layer that adds the RELATIONS between things to the document search.

Qdrant still finds the best chunks (that part is unchanged). This package adds a second store, Neo4j, holding the
companies, people, products, issues and contracts that a model read out of the same chunks, and the relations
between them. A question is answered from the best chunks plus the relations around the things they mention.

The work is done by framework parts, not by code of ours:

- `langchain_experimental.LLMGraphTransformer` reads a chunk and returns nodes and relationships (`extract.py`);
- `langchain_neo4j.Neo4jGraph` stores them and runs queries (`store.py`);
- the question flow is a LangGraph graph (`app/agent/workflow/graphs/graph_chat_graph.py`).

What stays ours is small: the allowed schema (`schema.py`), one fixed read-only Cypher query (`expand.py`), and the
rule that retrieved text is untrusted. The packages are an optional install (`evals/requirements-graph-rag.txt`),
so each is imported through `require()`, which says what to install instead of failing with a bare ImportError.
"""

from __future__ import annotations

import importlib
from types import ModuleType

INSTALL_HINT = (
    "Graph RAG needs the optional packages: run the API with "
    "`uv run --with-requirements evals/requirements-graph-rag.txt ...` "
    "(or `pip install -r evals/requirements-graph-rag.txt`)."
)


def require(module: str) -> ModuleType:
    """Imports an optional Graph RAG package, or raises one clear error saying how to install it."""
    try:
        return importlib.import_module(module)
    except ImportError as exc:
        raise RuntimeError(f"{INSTALL_HINT} (missing: {module})") from exc
