# Stage E7: Graph RAG (Python extension)

> **Level:** beginner friendly; read [Stage 4](04-retrieval-upgrade.md) first (how the best 🟪chunks are found). **Reading time:** about 12 minutes.
> **Roadmap:** [Extensions after parity](../roadmap.md#extensions-after-parity-from-2026-11-13) · **Decision:** [ADR 0049](../adr/0049-graph-rag-on-neo4j.md) · **List of Python-only additions:** [python-extensions](../python-extensions.md)

**AI colour code:** 🟪 concept · 🟦 framework or tool · 🟩 data store or service · 🟧 model. Unmarked technical terms are ordinary software. [A to Z list](../ai-terms.md)

## In one minute

Ordinary 🟪retrieval finds the 🟪chunks that are most *similar* to a question. That fails when the answer is a chain of facts spread over several documents: "Maya works at Acme", "Acme has a slow dashboard export", "that export is part of the Premium Operations Plan". **🟪Graph RAG** keeps those facts as a **🟪knowledge graph** (things joined by named relations) and, for each question, adds the relations around the best chunks to the answer's sources.

| Library idea | Project idea | In the code |
| --- | --- | --- |
| A card catalogue that says which books are similar | The 🟩Qdrant index: the best chunks, unchanged | `app/rag/retrieve.py` |
| A map of who is connected to whom | The 🟩Neo4j graph: Company, Person, Product, Issue, Contract and the relations between them | `app/graphrag/` |
| A clerk who reads each page and fills in the map | 🟦`LLMGraphTransformer`: a model reads each chunk into nodes and relations, limited to an allowed list | `app/graphrag/extract.py` |
| The note on each map pin saying which pages it came from | A `Document` node per chunk, `<file>#<chunk number>`, that `MENTIONS` what it names | `app/graphrag/ingest.py` |
| Looking up the pins near the pages you pulled | One fixed read-only 🟦Cypher query from the chunk keys | `app/graphrag/expand.py` |

## The two halves

![Graph RAG: the ingest writes the graph once, each question reads it](../img/diagrams/e7-graph-rag.png)

**Ingest (once, `just graph-ingest`).** The same 🟪chunks as the 🟩Qdrant index are read, one at a time, by a model through 🟦`LLMGraphTransformer`. It is given an allowed list (`app/graphrag/schema.py`) and keeps nothing outside it. 🟦`Neo4jGraph` writes the result. Every chunk is read **before** the old graph is cleared, so a failed run leaves the old graph as it was, and running it again never duplicates.

**Ask (each question, `POST /api/v1/chat/graph`).** One 🟦LangGraph graph (`guard -> retrieve -> expand -> answer`):

1. `guard`: the same 🟪prompt-injection check as every chat route.
2. `retrieve`: the existing search, unchanged (dense or hybrid, the optional 🟪reranker, the similarity floor).
3. `expand`: from the keys of those chunks, one fixed query finds the nodes they mention and the relations around them (`GRAPH_HOPS` 1 or 2, at most `GRAPH_MAX_FACTS`). If there is no graph, no 🟩Neo4j or no package, this step **fails open**.
4. `answer`: one model call. The sources are numbered: the chunks first (`[1]` to `[n]`), then the relations (`[n+1]` on), and the answer cites them like any source.

The response is the 🟪RAG route's (`message`, `citations`, `usage`, `guardrail`) plus a `graph` object:

```json
"graph": {
  "status": "ok",
  "hops": 1,
  "facts": [
    {"number": 2, "subject": "Maya Chen", "subjectType": "Person", "relation": "RAISED",
     "object": "Slow dashboard export", "objectType": "Issue",
     "sources": ["sample-data/documents/acme-call-renewal.md#0"]}
  ]
}
```

`status` is `ok`, `empty` (the graph had nothing around those chunks), `unavailable` (Neo4j or the packages could not be used; the answer came from the chunks alone) or `skipped` (no chunks were found, so there was nothing to expand from).

## Why a fixed query and not a model that writes Cypher

🟦LangChain also offers `GraphCypherQAChain`: a model writes the query. We do not use it. The question and the graph both contain text that came from documents, which is untrusted; a model-written query could be steered by it, the class itself needs `allow_dangerous_requests=True`, and a wrong query gives a wrong answer with no visible sign. Our query is read-only, takes two parameters (`chunk_keys`, `limit`) and is one of two texts (1 or 2 hops). The model only ever **reads facts the query returned**, and those are scanned and wrapped as untrusted like any 🟪chunk.

## What is a framework's work and what is ours

| Step | Who does it |
| --- | --- |
| Extraction 🟪prompt, JSON parsing, filtering to the allowed types | 🟦`LLMGraphTransformer` (`langchain-experimental` 0.4.2) |
| The 🟪chat model for extraction | 🟦`ChatOpenAI` (`langchain-openai` 1.8.7) over 🟩OpenRouter |
| Writing nodes and relations (idempotent MERGE), running queries | 🟦`Neo4jGraph` (`langchain-neo4j` 0.11.0) with APOC |
| The question flow, branching when nothing was 🟪retrieved | 🟦LangGraph |
| The allowed schema, the one query, the untrusted-text rules, the glue | Ours (a few hundred lines) |

## Limits, stated plainly

- `langchain-experimental` is marked **no longer actively maintained** by its authors. It works with the pinned versions; see [ADR 0049](../adr/0049-graph-rag-on-neo4j.md) for the maintained alternative.
- **No entity resolution:** if the model writes "Maya Chen" in one 🟪chunk and "Maya" in another, they are two nodes.
- Extraction quality depends on the model. A small free model often returns broken JSON for a chunk; that chunk is skipped and counted. Set `GRAPH_EXTRACT_MODEL` to a larger one.
- The graph is as fresh as the last `just graph-ingest`; re-ingesting the vector index does not update it.
- **Not measured:** how big the graph from the sample documents is, how many chunks a free model can be read for, or whether the answers improve. The tests here prove the flow, the safety rules and the storage, with a scripted model; they do not prove answer quality. An evaluation on questions that need two documents is the natural next step.

## How to try this PR

**Without a key and without 🟩Neo4j** (nothing changes by default):

```bash
cd apps/api-py && uv run pytest -q tests/test_graph_rag.py     # 17 pass, 4 skip (they need the optional packages)
curl -s -X POST localhost:8001/api/v1/chat/graph -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}]}'         # 409, and it says how to turn Graph RAG on
```

**With the optional packages, still no key and no 🟩Neo4j** (a scripted model and a fake graph):

```bash
just test-graph-rag          # the 4 tests marked graph_rag run; the one that needs a real Neo4j skips
```

**With a scratch 🟩Neo4j, still no key** (a real database, a scripted model):

```bash
just test-graph-neo4j        # starts a throw-away Neo4j on port 27687, runs the 4 tests including the real-database one, removes it
```

You should see the real-database test store the same small graph twice with no duplicates, and the 1-hop and 2-hop queries return different relations.

**With 🟩Neo4j and a key** (the real thing; the model can be wrong, so look at the result):

```bash
export OPENROUTER_API_KEY=...        # your own key, in your own shell
export GRAPH_EXTRACT_MODEL=google/gemma-4-31b-it:free   # optional: a larger model reads JSON better
just up                              # db, qdrant, api
just seed                            # the vector index (needs GOOGLE_API_KEY)
just up-graph                        # Neo4j (waits until it is healthy)
just graph-ingest                    # prints how many nodes and relations were written and how many chunks failed
docker compose stop api-py && just api-graph    # the API on this machine with the packages and GRAPH_RAG=on
curl -s -X POST localhost:8001/api/v1/chat/graph -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Who at Acme Fabrication raised the export problem, and which product does it affect?"}]}'
```

What to notice: `graph.facts` lists the relations the answer was given (numbered after the citations); the same question on `/chat/rag` has no such list. Open the Neo4j browser at http://localhost:7474 (user `neo4j`, password `customer_compass_dev` unless you set `NEO4J_PASSWORD`) and run `MATCH (a)-[r]->(b) RETURN a, r, b LIMIT 50` to see the graph. Stop Neo4j and ask again: the answer still comes, and `graph.status` says `unavailable`.
