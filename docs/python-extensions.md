# Python extensions

From 2026-11-13 the Java and Python editions grow **separately**, so the notes show what each stack teaches. The Java edition lists its own additions in [`java-extensions.md`](https://github.com/dsailajakrishna0-ship-it/customer-compass-v3-java/blob/main/docs/java-extensions.md). Everything on this page exists only in the Python edition.

**The shared API contract does not change.** Extensions are new routes, new settings and new code, never a change to a route or tool the Java edition has. The contract suite (`just test-contract`) and the 🟦MCP tool list (`contracts/mcp-tools.json`) keep passing unchanged, and the extra routes are documented here and in their stage guides, not in the shared [API reference](api-reference.md).

**AI colour code:** 🟪 concept · 🟦 framework or tool · 🟩 data store or service · 🟧 model. Unmarked technical terms are ordinary software. [A to Z list](ai-terms.md)

## E1: multi-source RAG with routing

Several 🟪knowledge bases (the CRM documents and, for example, a farm-supply handbook) and a model that searches across them. Different from 🟪multimodal RAG (one index holding many kinds of content). The Java edition did this first (its ADRs 0017 to 0019); the Python edition does the same three slices with its own idioms.

| Slice | What | Status |
| --- | --- | --- |
| E1.1 | A knowledge-base registry, a second corpus in its own collection, `GET /knowledge-bases`, `POST /knowledge-bases/{id}/ingest`, `POST /knowledge-bases/{id}/search`. [ADR 0029](adr/0029-knowledge-bases.md), [guide](stages/E1-multi-source-rag.md) | Merged |
| E1.2 | Three ways to decide where to search (a router, search everything and merge, an 🟪agent with a tool), on one route, `POST /chat/multi`, as one 🟦LangGraph graph. [ADR 0030](adr/0030-multi-source-strategies-as-a-graph.md) | In review |
| E1.3 | A replayable comparison of the three on the same 24 labelled questions as the Java edition, replayable without keys (`just eval-multi`, checked in CI). [ADR 0032](adr/0032-multi-source-strategy-results.md) | In review |

### The docs knowledge base (step 4)

The project's own documentation as one more knowledge base, `docs` ([ADR 0045](adr/0045-docs-knowledge-base.md)): ask "how do I run the application?" and get an answer that quotes the commands and names the page. Off by default.

| Route or setting | What it does |
| --- | --- |
| `DOCS_KNOWLEDGE_BASE=true` (and `DOCS_DIR`, `/docs` in Docker) | Adds the knowledge base `docs` (the pages at the top of `docs/` and `docs/stages/`, 28 pages, 1,020 🟪chunks) |
| `POST /api/v1/knowledge-bases/docs/ingest` | Rebuilds it from scratch |
| `POST /api/v1/knowledge-bases/docs/ingest?folder=stages` (or `folder=.`) | Adds or refreshes one folder only, so the 🟪embedding calls can be spread over days |
| `POST /api/v1/chat/multi` with `"strategy": "route"` | The router picks `docs` for how-to questions; the answer quotes commands exactly and names the page |

## E3: a supervisor with specialist agents

A coordinator model that decides, turn by turn, which specialist works next, with the rules in code (the twin of the Java edition's E3).

| Slice | What | Status |
| --- | --- | --- |
| E3.1 | `POST /agent/supervise`: a supervisor and five specialists (CRM facts, researcher, analyst, reviewer, drafter) as one 🟦LangGraph graph, the allowed lists in code, the decisions in the response, the same approval gate. [ADR 0033](adr/0033-supervisor-with-specialist-agents.md), [guide](stages/E3-supervisor.md) | In review |
| E3.2 | An answer team for plain questions (CRM facts, researcher, answerer; a grounded answer or a fixed "not found" text, no task, no gate), and the supervisor's own search words. [ADR 0034](adr/0034-answer-team-and-supervisor-queries.md) | In review |
| E3.3 | A replayable comparison with the fixed pipeline on the Java edition's ten golden cases: the harness (`just eval-supervisor`, `-check`, `-record`) is proved on a made-up recording; the recording is pending. [ADR 0035](adr/0035-supervisor-versus-pipeline-comparison.md) | In review |

| Route or setting | What it does |
| --- | --- |
| `POST /api/v1/agent/supervise` | The request of `/agent/recommend` (`message`, optional `model`); the response is the recommend shape plus `supervisor` (`turns`, `modelDecisions`, `codeDecisions`). A follow-up request runs the task team; any other message runs the answer team and gets `status: "answered"` with `message`, `grounded` and `citations` (no task). A completed run waits at the same gate: `POST /agent/confirm` |
| `SUPERVISOR_MAX_TURNS` | How often the supervisor may decide who works next (default 10); a run that hits it ends as `budget_exceeded` |

## E7: Graph RAG

| Sub-stage | What | Status |
| --- | --- | --- |
| E7 | An optional 🟪Graph RAG layer: 🟦`LLMGraphTransformer` reads the document 🟪chunks into a 🟩Neo4j 🟪knowledge graph (`just graph-ingest`), and `POST /chat/graph` answers from the best chunks plus the relations around them, as one 🟦LangGraph graph. [ADR 0049](adr/0049-graph-rag-on-neo4j.md), [guide](stages/E7-graph-rag.md) | In review |

| Route or setting | What it does |
| --- | --- |
| `POST /api/v1/chat/graph` | The `/chat/rag` body. `409` with instructions while `GRAPH_RAG=off`. The response is the 🟪RAG route's plus `graph`: `status` (`ok`, `empty`, `unavailable`, `skipped`), `hops`, and `facts` (each with a `number` that continues after the citations) |
| `GRAPH_RAG` | `off` (default) or `on` |
| `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, `NEO4J_DATABASE` | Where Neo4j is (defaults: `bolt://localhost:7687`, `neo4j`, the compose development password, `neo4j`) |
| `GRAPH_HOPS`, `GRAPH_MAX_FACTS` | How far from the things in the best chunks to look (1 or 2, default 1) and the most relations handed to the answer (default 20) |
| `GRAPH_EXTRACT_MODEL` | The model that reads documents into the graph (the default 🟪chat model when unset) |

## E8: Multimodal RAG

| Sub-stage | What | Status |
| --- | --- | --- |
| E8 | An optional 🟪Multimodal RAG layer: a 🟪vision model writes a 🟪caption for each picture (`just image-ingest`, 🟦LangChain `ChatOpenAI` with `.with_fallbacks`), the captions are searched like 🟪chunks in a collection of their own, and `POST /chat/images` lets a vision model look again at the best pictures with the question, as one 🟦LangGraph graph. [ADR 0050](adr/0050-multimodal-rag-with-captions.md), [guide](stages/E8-multimodal-rag.md) | In review |

| Route or setting | What it does |
| --- | --- |
| `POST /api/v1/chat/images` | The `/chat/rag` body. `409` with instructions while `MULTIMODAL_RAG=off`. The response is the 🟪RAG route's plus `images`: `search` and `look` (each with a `status`) and `sources` (each with a `number` that continues after the citations, its caption and `readFromPicture`) |
| `MULTIMODAL_RAG` | `off` (default) or `on` |
| `VISION_MODEL` | A vision model put first in the `vision` chain of `models.yaml` (the default chain is five free models, order provisional) |
| `IMAGES_DIR` | Where the pictures are (default `sample-data/images`); the `look` step opens files only inside it |
| `IMAGE_MAX_BYTES`, `IMAGE_MAX_PAGES` | The most bytes a file may have (5 MB) and the most pages read from one PDF (5) |
| `LOOK_MAX_IMAGES`, `MULTIMODAL_LOOK` | How many pictures are looked at again per question (2) and `off` to answer from captions alone |
| `IMAGE_HITS` | How many captions the search returns (2) |

## New routes and settings (E1.1 and E1.2)

| Route or setting | What it does |
| --- | --- |
| `GET /api/v1/knowledge-bases` | The 🟪knowledge bases (`crm` and the extra ones) with description, collection, `builtIn` and 🟪chunk count |
| `POST /api/v1/knowledge-bases/{id}/ingest` | Rebuilds an extra knowledge base from its folder; never touches the CRM documents (`crm` answers 400: use `POST /documents/ingest`); 502 with the summary if the run fails |
| `POST /api/v1/knowledge-bases/{id}/search` | `{"query": "...", "topK": 4}`: the chunks of that knowledge base only, with the 🟪RAG citation shape (`topK` 1 to 20) |
| `KNOWLEDGE_BASES` | A JSON list of `{"id", "label", "description", "source_dir"}`; the default is the farm-supply handbook in `sample-data/knowledge-bases/agri-supply/` |
| `POST /api/v1/chat/multi` | A chat question answered from several knowledge bases. Body: the usual chat body plus `"strategy"`: `route` (default), `all` or `agent` (anything else is a 422). The response adds `routing` (strategy, searched ids, reason, tools used, model calls) and a `knowledgeBase` on each citation |

## E4: conversation memory

The server keeps a chat's history between requests, so a client sends only the new message. The Java edition follows with a lab comparison (J8.6) on the same contract.

| Slice | What | Status |
| --- | --- | --- |
| E4.1 | An optional `conversationId` on the five chat routes, `POST/GET/DELETE /conversations`, a window of 20 messages and 16,000 characters, a 24-hour limit and a 1,000-conversation cap, Postgres tables (migration `0004`). [ADR 0036](adr/0036-conversation-memory.md), [guide](stages/E4-conversation-memory.md) | In review |

## E6: MCP capabilities

| Sub-stage | What | Status |
| --- | --- | --- |
| E6.1 to E6.5 | Resources and 🟪prompts on the 🟦MCP server, tools generated from the OpenAPI document (allowlist, reads only), a capability-listing client, 🟦LangChain 🟪MCP adapters in the comparison lab. [ADR 0046](adr/0046-tools-generated-from-openapi.md), [ADR 0047](adr/0047-mcp-resources-prompts-and-adapters.md), [guide](stages/E6-mcp-capabilities.md) | In review |

| Route or setting | What it does |
| --- | --- |
| `POST /api/v1/conversations` | Makes a conversation; `201` with `conversationId`, `createdAt`, `lastUsedAt`, `expiresAt` |
| `GET` and `DELETE /api/v1/conversations/{id}` | All stored messages (reading does not extend the time limit); delete at once (`204`) |
| `conversationId` in a chat body | The stored window goes before the new message; the answer adds `conversationId` and `memory.messagesUsed`, `memory.messagesStored` |
| `MEMORY_MAX_MESSAGES`, `MEMORY_MAX_CHARS`, `MEMORY_TTL_HOURS`, `MEMORY_MAX_CONVERSATIONS`, `MEMORY_MAX_STORED_MESSAGES` | The window, the time limit, the cap and the per-conversation bound (defaults 20, 16000, 24, 1000, 200) |
