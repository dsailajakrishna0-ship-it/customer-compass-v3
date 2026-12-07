"""Node `expand`: the relations around the things the best chunks mention (Neo4j), failing open."""

import asyncio
import logging
from dataclasses import asdict

from app import tracing
from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.state import GraphChatState
from app.config import get_settings
from app.graphrag.expand import expand_facts
from app.graphrag.schema import chunk_key
from app.graphrag.store import get_graph

logger = logging.getLogger("app.graphrag")


@plain_node
async def expand_node(state: GraphChatState) -> GraphChatState:
    """Looks up the entities the retrieved chunks mention, and the relations around them, with one fixed
    read-only query. FAILS OPEN: if the packages are missing, Neo4j cannot be reached or the query fails, the
    answer is written from the chunks alone and the response says the graph was unavailable (never why in
    detail: a driver message can carry an address)."""
    settings = get_settings()
    hops = settings.graph_hops
    keys = [chunk_key(c["source_path"], c["chunk_index"]) for c in state["found"]]
    with tracing.span(
        "graph.expand", "retriever", {"graph.hops": hops, "graph.chunks": len(keys)}
    ) as span:
        try:
            # the Neo4j driver is synchronous: run it off the event loop
            facts = await asyncio.to_thread(
                expand_facts, get_graph(), keys, hops, settings.graph_max_facts
            )
        except Exception as exc:  # noqa: BLE001 - fail open, whatever the graph side did
            logger.warning("graph_expand_failed error=%s", type(exc).__name__)
            span.set({"graph.status": "unavailable"})
            return {
                "facts": [],
                "graph": {"status": "unavailable", "hops": hops, "reason": type(exc).__name__},
            }
        span.set({"graph.status": "ok" if facts else "empty", "graph.facts": len(facts)})
    return {
        "facts": [asdict(fact) for fact in facts],
        "graph": {"status": "ok" if facts else "empty", "hops": hops},
    }
