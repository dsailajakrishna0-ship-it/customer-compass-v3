# Architecture decision records (ADRs)

One short file per decision, so the reason for a choice is not buried in a long stage document.

- Name files `NNNN-short-title.md`, numbered in order. Never reuse a number; supersede instead.
- Use the template below. Keep it to one page.
- Every tool adopted or rejected in V3 gets an ADR with the **pinned version** and a link to the eval or test that justified it (see [roadmap.md](../roadmap.md)).

| ADR | Title | Status |
| --- | --- | --- |
| [0001](0001-v3-goals-and-tooling-rule.md) | V3 goals and tooling rule | Accepted |
| [0002](0002-developer-tooling.md) | Developer tooling | Accepted |
| [0003](0003-ci-and-supply-chain-checks.md) | CI and supply-chain checks | Accepted |
| [0004](0004-release-and-image-publishing.md) | Release and image publishing | Accepted |
| [0005](0005-database-migrations.md) | Database migrations | Accepted |
| [0006](0006-evaluation-baseline.md) | Evaluation baseline | Accepted |
| [0007](0007-documentation-track.md) | Documentation track | Accepted |
| [0008](0008-config-and-logging.md) | Settings, model catalogue and structured logging | Accepted |
| [0009](0009-litellm-gateway.md) | The model gateway (LiteLLM) | Accepted |
| [0010](0010-cloud-only-models.md) | Cloud-only chat models | Accepted |
| [0011](0011-streaming-deferred.md) | Streaming answers (SSE): deferred | Accepted |
| [0012](0012-agent-limits.md) | Agent limits (steps and time) | Accepted (numbers pending) |
| [0013](0013-conflict-bot.md) | A conflict-resolving helper (Phase 1: a script run by hand) | Accepted |
| [0014](0014-native-tool-calling.md) | Native tool calling with Pydantic schemas | Accepted |
| [0015](0015-mcp-over-http-two-servers.md) | MCP over HTTP, with two interchangeable tool servers | Accepted |
| [0016](0016-spring-boot-mcp-server.md) | The Spring Boot MCP server | Accepted |
| [0017](0017-contract-and-internal-tests.md) | API-contract tests and internal tests | Accepted |
| [0018](0018-langgraph-graph-and-resume.md) | The agent as a LangGraph graph, and how a paused run resumes | Accepted |
| [0019](0019-hybrid-search-and-reranker.md) | Hybrid search with our own BM25 vectors, and a hosted free-tier reranker | Accepted |
| [0020](0020-multi-format-ingestion.md) | Reading PDF, Word and Excel: Docling where light, pypdfium2 for PDFs | Accepted |
| [0021](0021-embedding-models-and-reembedding.md) | Choosing the embedding model, and re-embedding when it changes | Accepted |
| [0022](0022-tracing-with-opentelemetry-and-langfuse.md) | Tracing with OpenTelemetry, shown in a self-hosted Langfuse | Accepted |
| [0023](0023-judged-evals-with-deepeval.md) | Judged answer-quality evals with DeepEval, a pinned judge and a replay cache | Accepted |
| [0024](0024-guard-comparison-and-pii.md) | Guard comparison (rules, classifier, Llama Guard, NeMo Guardrails) and an optional Presidio PII guard | Accepted |

## Template

```markdown
# NNNN — Title

- **Status:** Proposed | Accepted | Superseded by NNNN
- **Date:** YYYY-MM-DD
- **Roadmap sub-stage:** e.g. 1.2

## Context
What problem or choice, and which constraints apply.

## Decision
What we chose (with pinned version).

## Alternatives considered
Short list, with why each was not chosen.

## Consequences
What gets easier, what gets harder, what to re-check later.
```
| [0026](0026-chunker-manual-or-langchain.md) | The chunker: our fixed windows or LangChain's recursive text splitter | Accepted (manual stays the default) |
| [0027](0027-retrieval-manual-or-langchain.md) | Retrieval: our Qdrant query or LangChain's Qdrant vector store | Accepted (manual wins) |
| [0028](0028-agent-manual-or-prebuilt.md) | The agent's evidence step: our fixed graph or a LangChain prebuilt agent | Accepted (manual wins) |
| [0029](0029-knowledge-bases.md) | Knowledge bases: several corpora, each its own Qdrant collection (Python extension E1.1) | Accepted |
| [0046](0046-tools-generated-from-openapi.md) | MCP tools generated from the OpenAPI document through an allowlist, reads only (Python extension E6.3) | Accepted |
| [0047](0047-mcp-resources-prompts-and-adapters.md) | MCP resources and prompts; LangChain adapters stay client-side, in the lab (Python extension E6) | Accepted |
| [0048](0048-agents-nodes-graphs-layout.md) | Agents, nodes and graphs in their own packages, role-suffixed names (`_agent`, `_node`, `_graph`, `_run`), a convention test, node-run logs and span attributes; node name strings frozen | Accepted |
| [0049](0049-graph-rag-on-neo4j.md) | Graph RAG as an optional layer: LangChain `LLMGraphTransformer` and `Neo4jGraph`, Neo4j in a compose profile, a LangGraph question flow, one fixed read-only expansion query (Python extension E7) | Accepted |
| [0050](0050-multimodal-rag-with-captions.md) | Multimodal RAG as an optional layer: a vision model writes captions, the existing search finds them, a vision model looks again; LangChain `ChatOpenAI` with fallbacks, a LangGraph question flow, untrusted captions (Python extension E8) | Accepted |
