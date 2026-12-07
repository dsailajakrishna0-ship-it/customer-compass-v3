# ADR 0049: Graph RAG as an optional layer, with LangChain, Neo4j and LangGraph (Python extension E7)

Status: accepted, 2026-12-07. Python edition only (the Java edition follows after this is merged). The API contract is not changed: `POST /chat/graph` is a new route, like `/chat/multi` (ADR 0030), and every existing route behaves as before.

## Context

Vector search finds chunks that are *similar* to a question. It cannot follow a relation across documents: "Which issues affect the product that Acme's contract covers?" needs the contract chunk, the issue chunk and the link between them, and the best chunks for the question rarely include all three. Graph RAG stores the relations as a graph (things and named links) and adds the relations around the best chunks to the answer's sources.

The brief was to build it with framework parts and as little hand-written code as possible.

## Decision

1. **Qdrant stays.** It still finds the best chunks (`retrieve_relevant_chunks`, dense or hybrid, the reranker, the similarity floor). Graph RAG adds a second store beside it; it replaces nothing.
2. **Neo4j 5.26 (long-term support, Community edition) in a compose profile `graph`**, so `just up` is unchanged. APOC is installed by the image (`NEO4J_PLUGINS`) because LangChain's `Neo4jGraph.add_graph_documents` calls `apoc.merge.*`.
3. **Extraction: `LLMGraphTransformer`** (`langchain-experimental` 0.4.2) reads each chunk into nodes and relationships, limited to a fixed schema (`app/graphrag/schema.py`: Company, Person, Product, Issue, Contract and eight allowed relations; `strict_mode` drops everything else). The chat model is LangChain's `ChatOpenAI` pointed at OpenRouter, with `ignore_tool_usage=True` (a JSON reply in text), because free-tier models do not all support tool calling.
4. **Storage and queries: `Neo4jGraph`** (`langchain-neo4j` 0.11.0). Each chunk is written as a `Document` node whose id is `<file>#<chunk number>` and which `MENTIONS` the nodes read from it. That key is how a Qdrant hit finds its place in the graph (Qdrant's own point ids are random on every ingest, a file and chunk number are not).
5. **The question flow is a LangGraph graph** (`graph_chat_graph.py`: `guard -> retrieve -> expand -> answer`, with a conditional edge that skips `expand` when nothing was retrieved), in the same agents/nodes/graphs/runs layout as ADR 0048.
6. **Expansion is one fixed, read-only, parameterised Cypher query, not `GraphCypherQAChain`.** `expand` takes the chunk keys, finds the nodes those chunks mention, and returns the relations around them (1 or 2 hops, chosen between two query texts; at most `GRAPH_MAX_FACTS`). Reasons: a model writing Cypher from a question would be writing database queries driven by text that came from documents (untrusted); the framework class itself requires `allow_dangerous_requests=True`; and a wrong query gives a wrong answer with no sign of it. Here the model never touches the database. A test checks the two texts contain no write keyword and take exactly two parameters.
7. **Fail open.** If the optional packages are missing, Neo4j is unreachable or the query fails, the answer is written from the chunks alone and the response says `graph.status: "unavailable"` with the exception's class name only (a driver message can carry an address or credentials).
8. **Relations are untrusted text.** Each relation's text goes through the same scan, redaction and `<untrusted_context>` wrapping as a chunk, and its detections go to the same audit log under the endpoint `chat/graph`.
9. **Ingestion replaces the graph** (`just graph-ingest`): every chunk is read first, in memory; only then is the old graph cleared and the new one written, so a failed run leaves the previous graph as it was and a re-run never duplicates. A chunk the model cannot be read for is skipped and counted; if every chunk fails nothing is cleared.
10. **Off by default.** `GRAPH_RAG=off`: the route answers `409` saying how to turn it on, no package is imported and no connection is made. The packages are an optional install (`evals/requirements-graph-rag.txt`), outside `uv.lock`, like `requirements-frameworks.txt`.

## Consequences

- **Framework parts do the heavy work** (extraction prompt and parsing, schema filtering, graph writes, the driver, the graph runtime). What is ours: the schema, one query, the untrusted-text rules, and the glue.
- **`langchain-experimental` is "no longer actively maintained"** (its own deprecation warning, and its dependency `langchain-community` carries the same notice). `LLMGraphTransformer` works today with the pinned versions, but it will not get fixes. The maintained alternative is `neo4j-graphrag`'s `SimpleKGPipeline` (Neo4j's own package, already a dependency of `langchain-neo4j`), which also does entity resolution, but it has its own LLM and embedder interfaces and would need adapters for OpenRouter and our embeddings. We chose the LangChain route because it is what the brief named and the smaller change; switching is confined to `extract.py`.
- **No entity resolution.** "Maya Chen" and "Maya" are two nodes if the model writes them differently; the extraction instructions ask for full names as written, nothing more. Questions about a thing the model named inconsistently will miss relations.
- **Extraction quality depends on the model.** The default chat model is a 2.6B free model; reading JSON out of text is exactly what small models do badly. `GRAPH_EXTRACT_MODEL` can name a larger one. Nobody has run the ingestion with a real model yet (no key in the build environment), so the size and quality of the graph from the real sample documents are **not measured**.
- **Relations are only as fresh as the last `graph-ingest`**, and the graph is not updated when the vector index is re-ingested. Chunk keys line up as long as both read the same files with the same chunker.
- **One more service to run**, and its Community edition licence is GPLv3.
- **The API image does not contain the optional packages.** With `GRAPH_RAG=on` in the container the route answers from chunks and reports `unavailable`; run the API on the machine with `just api-graph` (or add the requirements to the image yourself).
- **The Java edition** has no LLM graph-extraction framework class (LangChain4j and Spring AI offer Neo4j stores and retrievers, not an extractor). Its twin will use their stores and a prompt on our gateway for extraction; that gap is stated here so it is not a surprise.
