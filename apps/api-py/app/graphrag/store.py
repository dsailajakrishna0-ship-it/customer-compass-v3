"""The graph store: LangChain's `Neo4jGraph` over the Neo4j in docker-compose (profile `graph`).

`Neo4jGraph` does the storing (`add_graph_documents`, one MERGE per node and relationship, so writing the same
graph twice adds nothing) and the querying (`query`). Needs Neo4j with the APOC plugin: the compose service sets
it up. The schema is not refreshed on connect (`refresh_schema=False`), which also keeps a connection from
failing on a database that is still empty.
"""

from __future__ import annotations

import functools
from typing import Any

from app.config import get_settings
from app.graphrag import require
from app.graphrag.schema import CHUNK_LABEL, ENTITY_LABEL


@functools.cache
def get_graph() -> Any:
    """The connection, built once. Raises `RuntimeError` when the optional packages are missing and the
    driver's own error when Neo4j cannot be reached; callers that must not fail turn either into "unavailable"."""
    settings = get_settings()
    module = require("langchain_neo4j")
    return module.Neo4jGraph(
        url=settings.neo4j_uri,
        username=settings.neo4j_user,
        password=settings.neo4j_password.get_secret_value(),
        database=settings.neo4j_database,
        refresh_schema=False,
    )


def reset_connection() -> None:
    """Forgets the cached connection (tests, and a settings change)."""
    get_graph.cache_clear()


def clear_graph(graph: Any) -> None:
    """Removes what graph ingestion wrote (extracted nodes, chunk nodes, their relationships) and nothing
    else, so a re-run replaces the graph instead of adding to it."""
    graph.query(f"MATCH (n) WHERE n:{ENTITY_LABEL} OR n:{CHUNK_LABEL} DETACH DELETE n")


def counts(graph: Any) -> dict[str, int]:
    """How many chunk nodes, extracted nodes and relationships between extracted nodes the graph holds."""

    def count(cypher: str) -> int:
        return int(graph.query(cypher)[0]["n"])

    return {
        "chunks": count(f"MATCH (d:{CHUNK_LABEL}) RETURN count(d) AS n"),
        "entities": count(f"MATCH (e:{ENTITY_LABEL}) RETURN count(e) AS n"),
        "relations": count(f"MATCH (:{ENTITY_LABEL})-[r]->(:{ENTITY_LABEL}) RETURN count(r) AS n"),
    }
