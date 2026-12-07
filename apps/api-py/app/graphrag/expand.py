"""Expanding the best chunks with the relations around the things they mention.

One fixed, read-only Cypher query, run through `Neo4jGraph.query` with parameters:

    chunk keys (from the Qdrant hits) -> the entities those chunks MENTION -> the relations around them

Why a fixed query and not `GraphCypherQAChain` (a model that writes Cypher): the model would be writing queries
against a database from text that came from documents (untrusted), the framework class itself needs
`allow_dangerous_requests=True`, and a wrong query gives a wrong answer without any sign of it. Here the model
never touches the database; it only reads facts this query returned (ADR 0049).

The number of hops is chosen between two query texts (1 or 2), never built from input, and the number of facts is
a `LIMIT` parameter, so the query cannot grow with the data.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.graphrag.schema import CHUNK_LABEL, ENTITY_LABEL

_START = f"""
MATCH (d:{CHUNK_LABEL}) WHERE d.id IN $chunk_keys
MATCH (d)-[:MENTIONS]->(e:{ENTITY_LABEL})
WITH DISTINCT e
"""

_ONE_HOP = (
    _START
    + f"""
MATCH (e)-[r]-(:{ENTITY_LABEL})
WITH DISTINCT r
"""
)

# every node on the path must be an extracted node: a path through a chunk node would link unrelated things
_TWO_HOPS = (
    _START
    + f"""
MATCH p = (e)-[*1..2]-(:{ENTITY_LABEL})
WHERE all(x IN nodes(p) WHERE x:{ENTITY_LABEL})
UNWIND relationships(p) AS r
WITH DISTINCT r
"""
)

_RETURN = f"""
WITH r, startNode(r) AS s, endNode(r) AS o
RETURN s.id AS subject,
       [l IN labels(s) WHERE l <> '{ENTITY_LABEL}'][0] AS subject_type,
       type(r) AS relation,
       o.id AS object,
       [l IN labels(o) WHERE l <> '{ENTITY_LABEL}'][0] AS object_type,
       [(x:{CHUNK_LABEL})-[:MENTIONS]->(s) | x.id][..3] AS sources
ORDER BY subject, relation, object
LIMIT $limit
"""

QUERIES = {1: _ONE_HOP + _RETURN, 2: _TWO_HOPS + _RETURN}


@dataclass(frozen=True)
class GraphFact:
    subject: str
    subject_type: str
    relation: str
    object: str
    object_type: str
    sources: tuple[str, ...]  # keys of the chunks that mention the subject (file#chunk number)

    @property
    def text(self) -> str:
        return f"{self.subject} ({self.subject_type}) {self.relation} {self.object} ({self.object_type})"


def expand_facts(graph: Any, chunk_keys: list[str], hops: int, limit: int) -> list[GraphFact]:
    """The relations around the entities mentioned in the given chunks (at most `limit`, in a stable order)."""
    if not chunk_keys:
        return []
    rows = graph.query(QUERIES[hops], {"chunk_keys": chunk_keys, "limit": limit})
    return [
        GraphFact(
            subject=str(row["subject"]),
            subject_type=str(row["subject_type"] or "Thing"),
            relation=str(row["relation"]),
            object=str(row["object"]),
            object_type=str(row["object_type"] or "Thing"),
            sources=tuple(str(s) for s in row["sources"] or []),
        )
        for row in rows
    ]
