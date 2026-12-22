# 00 Frozen specification: Customer Compass V3 (Python edition)

Classification: Private – Draft · Version 0.1 · Applies to: V2 baseline, Stages 0 to 5, Extensions E1, E3 to E8 · Audience: owner, Technical Architect, reviewers

`[ARCH]` This document freezes **what the product is supposed to do** as of **2026-12-22**, written the way a startup would freeze a specification before building. It is rebuilt from the project's own specification-level documents only (README, roadmap, ADRs, stage guides, API reference, MCP contract). No source code, migration, test or eval run output was opened. The plan in [01-architecture-document-plan.md](01-architecture-document-plan.md) reads the "spec traits" table in section 00.9 to decide which architecture documents are needed.

**How to read the source tags.** Every fact names where it comes from. Short names: `roadmap` = [docs/roadmap.md](../../roadmap.md); `arch` = [docs/architecture.md](../../architecture.md); `api` = [docs/api-reference.md](../../api-reference.md); `ext` = [docs/python-extensions.md](../../python-extensions.md); `port` = [docs/port-status.md](../../port-status.md); `stack` = [docs/tech-stack.md](../../tech-stack.md); `contract` = [contracts/mcp-tools.json](../../../contracts/mcp-tools.json); `ADR n` = [docs/adr/](../../adr/README.md). `TBD` means no document says; it is listed in the gaps at the end, never guessed.

> **Why this matters:** a frozen spec gives every later document (diagrams, NFR sheet, threat model) one agreed thing to point at. If a diagram and this page disagree, one of them is wrong and the review should catch it.

## 00.1 Purpose and users

- **Purpose.** A small-business CRM used as an **AI learning project**: chat over CRM facts and documents (RAG), tool calling over MCP, prompt-injection guardrails, evaluation and a human-in-the-loop agent. All data is synthetic. (README, intro)
- **V3 idea.** V3 starts fresh from V2 (tag `v2-final`). V2 hand-built every piece; V3 replaces hand-written plumbing with open-source frameworks one stage at a time, measuring each change against a saved baseline. (README; roadmap, intro)
- **Users.** The owner first, then teammates new to AI, then a wider audience. (ADR 0007, Context) The application's own end user is a small-business CRM user who browses companies and asks questions. No user roles or accounts exist today; authentication is planned in Stage 6.1. (api, Conversation memory section; roadmap, Stage 6)
- **Deployment status.** "It is not deployed anywhere." (SECURITY.md) It runs locally with Docker Compose. (README, Quick start)

> **Why this matters:** a learning project with synthetic data needs fewer controls than a production system. This page records that on purpose, so a later production step knows exactly what is missing.

## 00.2 Scope

**In scope (specified):**

| Area | Source |
| --- | --- |
| React + Vite web UI: dashboard and chat | README, repository layout; `arch` |
| FastAPI backend with Postgres (CRM data, tasks, audit logs, memory) and Qdrant (document vectors) | `arch`, "Why two databases" |
| Cloud-hosted chat models through one gateway; Google embeddings | ADR 0009, ADR 0010; `arch` |
| Two interchangeable MCP tool servers (Python, Java) sharing one contract | ADR 0015, ADR 0016, `contract` |
| Evaluation suites with a saved baseline | ADR 0006, ADR 0023, ADR 0024 |
| Python-only extensions E1, E3, E4, E5, E6, E7, E8 | `ext`; `roadmap`, "Extensions after parity" |

**Out of scope or deferred (specified):**

| Item | Where it says so |
| --- | --- |
| Local chat models (removed) | ADR 0010 |
| Streaming answers (deferred, with triggers to revisit) | ADR 0011 |
| Real customer data; secrets in the repo | SECURITY.md; CONTRIBUTING.md item 7 |
| Support tickets, contracts and meeting-notes CRM modules, authentication, per-tool permissions | `roadmap`, Stage 6 (Planned) |
| More agents (triage, renewal-risk, meeting summariser) | `roadmap`, Stage 7 (Planned) |
| Add-company form, upload UI | `roadmap`, Stage 8 (Planned) |
| `claims-compass-v1`, `inbox-compass-v1` sibling repos | `port` (Deferred) |
| The Java edition's own application (separate repo; only its MCP server lives here) | `port`; ADR 0016 |
| Public deployment, hosting, production operations | SECURITY.md ("not deployed anywhere"); no deployment document exists, `TBD` |

> **Why this matters:** most "missing" documents (runbooks, DR plan, SLOs) are missing because their subject is out of scope. Scope is the first filter in the plan.

## 00.3 Functional requirements

Each requirement has an ID used by diagrams and the traceability table. "Status" is the stage status reported in `roadmap` and `ext`, not a result re-checked here.

| ID | Requirement | Source | Reported status |
| --- | --- | --- | --- |
| FR-1 | The UI lists companies and shows one company with its contacts, deals and interactions (`GET /companies`, `GET /companies/{id}`). | `api`, companies sections | V2 seed |
| FR-2 | General chat (`POST /chat`) answered by a cloud model chosen per request, with an ordered fallback chain, retries and one safe error when all fail. | `api`; ADR 0009, ADR 0010 | Stage 1 Done |
| FR-3 | Grounded document chat (RAG, `POST /chat/rag`): retrieve chunks above a similarity floor, answer with numbered citations; if nothing clears the floor, return a canned "nothing relevant" answer with no model call. | `arch`, request flow; ADR 0031 | Stage 3 (V2) |
| FR-4 | CRM chat (`POST /chat/crm`): a router decides between structured CRM facts, documents or both; retrieval is scoped to the named company. | `arch`, request flow | V2 seed |
| FR-5 | Document ingestion: read Markdown, PDF, Word, Excel (sidecar metadata for non-Markdown), chunk, embed, store in Qdrant plus a run record in Postgres; list documents and the last 10 runs. Embedding happens before the old index is replaced. | `api`, documents sections; ADR 0020, ADR 0044 | Stage 4.2 done |
| FR-6 | Retrieval options: dense (default) or hybrid keyword+meaning search with rank fusion; an optional hosted reranker (off by default); the index records its embedding model and refuses mismatches. | ADR 0019, ADR 0021 | Stage 4 (4.1, 4.3) |
| FR-7 | Tool-calling chat (`POST /chat/tools`): the model may call four MCP tools (`get_company_summary`, `get_open_deals`, `search_documents`, `create_followup_task`) through native tool calling; the caller may pick the tool server (`fastmcp` or `springboot`). | `api`; ADR 0014, ADR 0015; `contract` | Stage 2 Done (tool-call eval check pending) |
| FR-8 | Writes need human confirmation: `create_followup_task` has two steps (`proposed`, `confirmed`); the system, not the model, sets `confirm` from the user's own latest message. | ADR 0014; `api`, tool-audit-log | Stage 2 |
| FR-9 | Prompt-injection guardrails on user input, retrieved documents, tool results and model output: matched text is neutralised (redacted), not blocked; every response carries a `guardrail` object; detections are stored. Optional classifier mode and optional PII guard (`PII_MODE`). | `api`, Guardrail object; ADR 0024 | V2 Stage 8; PII guard optional |
| FR-10 | Audit: every MCP tool call is recorded (`GET /tool-audit-log`); every guardrail detection is recorded (`GET /security-audit-log`); confirmed tasks are listed (`GET /tasks`). | `api` | V2 Stages 8, 9 |
| FR-11 | Account follow-up agent: `POST /agent/recommend` analyses an account with bounded steps and **never writes**; it ends at an approval gate; only `POST /agent/confirm` creates a task. The pause survives an API restart. | `api`; ADR 0012, ADR 0018 | Stage 3 Done (live test is the owner's) |
| FR-12 | Every chat response carries a `usage` object (model, tokens, latency, estimated cost, fallback used). | `api`, Usage object | Stage 1 |
| FR-13 | Evaluation: golden sets for retrieval, tools, agent and adversarial inputs; judged answer quality; guard comparison; results compared with a committed baseline. | ADR 0006, ADR 0023, ADR 0024 | Stage 5 (5.1 to 5.4 merged) |
| FR-14 | Observability: a request id on every response and log line; optional OpenTelemetry traces sent to self-hosted Langfuse; content capture is a separate off-by-default switch. | `api`, Conventions; ADR 0022 | Stage 5.1 merged |
| FR-15 | Multi-source RAG (E1): named knowledge bases, each its own collection; `POST /chat/multi` with strategies `route`, `all`, `agent`. | ADR 0029, ADR 0030 | E1.1 to E1.3 merged |
| FR-16 | Supervisor (E3): `POST /agent/supervise` with a supervisor and five specialists under code-enforced allowed lists; an answer team for plain questions; same approval gate. | ADR 0033, ADR 0034 | E3.1, E3.2 merged; E3.3 in review |
| FR-17 | Conversation memory (E4): optional `conversationId`, windowed history, time limit and caps, create/read/delete routes. | ADR 0036 | E4.1 in review |
| FR-18 | Comparison lab (E5): the same small modules (tool calling, ingestion, retrieval, observability, approval-pause agent, memory, multi-agent patterns) built with LangChain and LangGraph as separate backends. | ADR 0037 to ADR 0043; E5 guide | E5.1 to E5.7 merged |
| FR-19 | MCP capabilities (E6): read-only MCP resources and prompts, tools generated from the OpenAPI document through an allowlist, a capability-listing client. | ADR 0046, ADR 0047 | In review |
| FR-20 | Graph RAG (E7), optional and off by default: entities and relations in Neo4j expand the best chunks (`POST /chat/graph`). | ADR 0049; `ext` | Merged; not measured with a real model |
| FR-21 | Multimodal RAG (E8), optional and off by default: a vision model captions pictures; captions are searched; a vision model looks again (`POST /chat/images`). | ADR 0050; `ext` | In review; not measured with a real model |
| FR-22 | Model catalogue (`GET /llm/models`) with a saved fallback list; MCP server listing with reachability (`GET /mcp/servers`); health check that includes Postgres (`GET /health`). | `api` | Stages 1, 2 |

> **Why this matters:** each FR is a promise the owner can test. Diagrams point back to these IDs so a reader can ask "which requirement does this arrow serve?".

## 00.4 Quality attributes

The NFR list, with targets only where a document gives one, is in [02-nfr-sheet.md](02-nfr-sheet.md). The attributes in scope are: reliability of model calls, graceful failure, bounded agent behaviour, safety of writes, privacy, retrieval quality, answer quality, latency, cost, observability, contract stability, supply-chain hygiene, reproducible evaluation, retention, access control, capacity and availability. Most numeric targets are `TBD`.

## 00.5 External systems and providers

| System | Role | Source |
| --- | --- | --- |
| OpenRouter (hosted free-tier chat models) via LiteLLM | Chat and agent generation | ADR 0009, ADR 0010 |
| Google `gemini-embedding-001` (768 numbers) | Embeddings for documents and questions | `arch`; ADR 0044 |
| Optional: FastEmbed local embedding model (comparison only) | Embedding comparison | ADR 0021 |
| Optional: Voyage AI or Cohere rerank API | Reranker, off by default | ADR 0019 |
| Optional: Neo4j 5.26 (compose profile `graph`) | Graph RAG | ADR 0049 |
| Optional: Langfuse (self-hosted, compose profile `observability`) | Trace viewer | ADR 0022 |
| Optional: Presidio, NeMo Guardrails, Llama Guard (measured; Presidio optional in app) | PII and guard comparison | ADR 0024 |
| DeepEval judge model on OpenRouter; promptfoo | Evaluation | ADR 0023; ADR 0006 |
| GitHub Actions, GHCR, Dependabot, gitleaks, Trivy, pip-audit | CI, release, supply-chain checks | ADR 0003, ADR 0004 |
| Spring Boot MCP server (own container) | Second tool server | ADR 0016 |

## 00.6 Data

Entities as named in `api` and the ADRs. Column lists are only those the API reference shows; anything else is `TBD` (the schema lives in migrations, which this plan did not read). The logical model and PII register are in [13-data-model-with-pii.md](../diagrams/13-data-model-with-pii.md).

| Entity | Store | Holds | Personal data? |
| --- | --- | --- | --- |
| Company | Postgres | name, industry, website, relationship status | Business data; synthetic |
| Contact | Postgres | full name, job title, email | **Yes (synthetic)** |
| Deal | Postgres | name, amount, status, expected close date | Business data |
| Interaction | Postgres | type, subject, time, summary | Free text; may name people |
| Document, Ingestion run | Postgres | title, type, source path, company, chunk count; run status and counts | No (metadata) |
| Document chunk | Qdrant | chunk text and vectors, payload (company, page, sheet, knowledge base) | Text of synthetic documents; may name people |
| Task | Postgres | company, note, status, created time | Free-text note |
| Tool audit log | Postgres | tool, arguments, status, result summary, company | Arguments may carry names and notes |
| Security audit log | Postgres | event type, endpoint, pattern, location, excerpt | Excerpt is user or document text |
| Conversation, message (E4) | Postgres | id, timestamps; role and content per message | **Yes:** free user text |
| Agent checkpoint (3.2b) | Postgres, library-created | run state of a paused agent | State content `TBD`; contains drafted note |
| Knowledge bases, graph, image captions (E1, E7, E8) | Qdrant collections, Neo4j | chunks, entities and relations, captions | As the source documents |
| Traces (optional) | Langfuse stores | counts and names; text only if content capture is on | Only if capture is on |

**Constraints.** Synthetic data only (CONTRIBUTING.md item 7; SECURITY.md). Never commit secrets or real personal data. Retention rules that exist: conversations 24 hours after last use, 1,000 conversation cap, 200 stored messages per conversation (ADR 0036); security audit rows are kept under a retention setting, `SECURITY_AUDIT_RETENTION_DAYS` (ADR 0022 decision 9); its value is `TBD` here because the only place found that states it is a V2 history document, which this plan does not use. Retention for tool audit, tasks, checkpoints and traces: `TBD`.

## 00.7 Constraints and decisions already taken

- **Constraints:** open-source frameworks and tooling; model APIs may be free-tier hosted; cloud-only chat models, free tiers only (roadmap, "Decisions carried over"; ADR 0001, ADR 0010). Free OpenRouter models allow about 50 requests a day in total (ADR 0023, as measured 2026-11-13). Every write stays behind human confirmation, the guardrails and the audit log (roadmap).
- **Decisions:** 50 ADRs, [0001 to 0050](../../adr/README.md). Groupings used by this plan: tooling and delivery (0001 to 0008, 0013, 0017); model layer (0009 to 0012); tools and MCP (0014 to 0016, 0046, 0047); agents and graphs (0018, 0028, 0033 to 0035, 0041, 0043, 0048); retrieval (0019 to 0021, 0025 to 0027, 0029 to 0032, 0044, 0045, 0049, 0050); observability and evaluation (0022 to 0024, 0040); memory (0036, 0042); comparison lab (0037 to 0043).
- **ADR index status.** The index lists each ADR with its status (Accepted; 0012 "Accepted (numbers pending)") in [docs/adr/README.md](../../adr/README.md). The architecture documents cite ADRs, they do not copy the index.

## 00.8 Version lineage

| Version | What it is | Source |
| --- | --- | --- |
| V2 baseline | Hand-built Stages 1 to 10, frozen at tag `v2-final`; kept as the "before" | README; `roadmap`; docs/v2-baseline (history) |
| V3 Stage 0 | Foundation: tooling, CI, CD, migrations, evaluation baseline, documentation track | roadmap, Stage 0; Done |
| V3 Stage 1 | Model layer, cloud-only, LiteLLM gateway | roadmap; ADR 0008 to ADR 0012; Done |
| V3 Stage 2 | Tools and MCP: native tool calling, MCP over HTTP, Spring Boot server | ADR 0014 to ADR 0017; Done except a tool-call eval check |
| V3 Stage 3 | LangGraph port with Postgres checkpointer and approval pause | ADR 0018; Done (live test is the owner's) |
| V3 Stage 4 | Retrieval upgrade: hybrid, reranker, multi-format, embedding models | ADR 0019 to ADR 0021; roadmap says in progress (4.3 in review) |
| V3 Stage 5 | Observability and evals: tracing, judged evals, guard comparison, agentic retrieval | ADR 0022 to ADR 0028; roadmap says in progress (5.1 to 5.4 merged) |
| Stages 6 to 9 | CRM modules and auth, more agents, product features, close-out | roadmap; Planned |
| Extensions (Python only, from 2026-11-13) | E1 multi-source RAG; E3 supervisor; E4 memory; E5 comparison lab; E6 MCP capabilities; E7 Graph RAG; E8 Multimodal RAG | `ext`; `roadmap` |

The task brief mentions E1 to E6. The repository documents E1, E3, E4, E5, E6, E7 and E8; no E2 appears in the Python documents. This is recorded as a spec gap, not guessed.

Sibling: the Java edition ([customer-compass-v3-java](https://github.com/dsailajakrishna0-ship-it/customer-compass-v3-java)) follows by about one stage and must never change the API contract (`port`, "The rule").

## 00.9 Spec traits

These traits feed the decision rules in plan Part A.

| Trait | Value | Evidence |
| --- | --- | --- |
| Has persistent data stores | Yes: Postgres, Qdrant; optional Neo4j | `arch`; ADR 0049 |
| Has more than one deployable container | Yes: web, API, MCP servers, databases, optional Langfuse, Neo4j | `arch`; ADR 0015 |
| Has async or long-running flows | Yes: agent runs up to 180 s; a paused run waits for a human | ADR 0012, ADR 0018 |
| Has stateful lifecycles | Yes: agent run, tool task (proposed/confirmed), ingestion run, conversation | `api`; ADR 0036 |
| Has external integrations | Yes: OpenRouter, Google embeddings, optional rerank, Langfuse, Neo4j | 00.5 |
| Handles personal data | Yes, synthetic only (contacts, free text, conversations) | 00.6 |
| Has AI components | Yes: models, RAG, agents, prompts, guards, evals | all |
| Has autonomous or semi-autonomous actions | Yes, gated by human approval | FR-8, FR-11 |
| Has multi-tenant data | No: no tenants or accounts; company scoping is a CRM filter | ADR 0036 |
| Has authentication and roles | No today; planned (Stage 6.1) | `roadmap` |
| Has a public API | No public exposure; an HTTP API with a contract shared with a sibling repo | `port`; ADR 0017 |
| Has events or queues | No message broker or event bus is documented | no document; `TBD` |
| Deployed to a production environment | No | SECURITY.md |
| Has an SLA or on-call | No (`TBD`) | no document |
| Has multiple implementations of one contract | Yes: two MCP servers, Python and Java API editions | ADR 0015; `port` |
| Has multiple versions in flight | Yes: V2 baseline, V3 stages, extensions | 00.8 |

## Spec gaps found while writing this document

1. No E2 extension in the Python documents (brief said E1 to E6).
2. Roadmap status rows and `port` say Stage 4 and 5 are "in progress", while `port` also says "Stage 5 done (5.1 to 5.5 merged)". The two documents disagree; the stage status here follows `roadmap` and flags this.
3. Column-level schema, checkpoint tables, and Postgres retention for audit and checkpoints are only in migrations or code: `TBD`.
4. No latency, availability, capacity or cost-ceiling targets are stated anywhere.
5. No threat model, data classification or disaster recovery document exists.
6. Stage 6 to 9 content is a one-line plan; no functional detail to freeze.

## Assumptions and open questions

- Assumption: the spec is frozen for the Python edition only; the Java application is a sibling and is out of scope except for its MCP server and the shared contract.
- Assumption: "Applies to" lists every stage and extension the docs describe, including in-review ones.
- Open: is Stage 6 (auth, new CRM modules) part of the first freeze or a later version?
- Open: should the comparison lab (FR-18) be treated as part of the product or as a separate learning artefact?
- Open: which model-quality targets (retrieval recall, faithfulness) become formal acceptance criteria?

Before sharing: confidentiality check, review assumptions, confirm classification label.
