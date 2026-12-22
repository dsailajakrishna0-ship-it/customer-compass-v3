# 10 C4 views: context, containers, components

Classification: Private – Draft · Version 0.1 · Applies to: Stages 0 to 5, Extensions E1, E3 to E8 · Audience: owner, Technical Architect, new engineers, reviewers

`[ARCH]` Four diagrams in the C4 style (plain boxes and arrows): 10.1 context (level 1), 10.2 containers (level 2), 10.3 and 10.4 components of the API container (level 3, split in two so each stays readable). Built from [docs/architecture.md](../../architecture.md), the ADRs and [docs/api-reference.md](../../api-reference.md) only; no code was read. Requirement IDs (FR, NFR) are in [00](../non-diagrams/00-specification-frozen.md) and [02](../non-diagrams/02-nfr-sheet.md). Colours and tags: [03](../non-diagrams/03-conventions-and-colour-legend.md).

> **Why this matters:** one picture per zoom level lets a newcomer start at "who uses this and what does it talk to" and only then go inside. Each arrow names its protocol so a reviewer can ask what could go wrong on that hop.

**Shared legend (all four diagrams).**

| Colour | Tag | Meaning |
| --- | --- | --- |
| Blue | `[APP]` | Business domain |
| Green | `[SRE]` | What on-call watches or acts on |
| Purple | `[AI]` | Models, agents, prompts, retrieval, guardrails, evaluation |
| Amber | `[ARCH]` | Structural mechanism or contract |
| Grey | neutral | People and outside systems |
| Dashed border or "(optional)" | | Off by default, enabled by a setting or compose profile |

Arrow labels read `R<number> interaction, protocol`. The relationship table under each diagram maps R numbers to FR or NFR IDs.

---

## 10.1 Level 1: system context

`[ARCH]` **Level:** C4 level 1. **Audience:** everyone, including non-technical reviewers. **Purpose:** the system as one box, its users and the outside services it relies on.

```mermaid
flowchart LR
  user["Person: CRM user<br/>browses companies, asks questions,<br/>approves follow-up tasks"]
  dev["Person: Developer or owner<br/>runs ingestion and evaluation"]
  sys["System: Customer Compass V3<br/>CRM chat, RAG, tools, agents (synthetic data)"]
  llm["External: OpenRouter<br/>hosted chat models"]
  emb["External: Google embeddings<br/>gemini-embedding-001"]
  rr["External (optional): rerank API<br/>Voyage AI or Cohere"]
  lf["External (optional): Langfuse<br/>trace viewer, self-hosted"]

  user -->|"R1 asks, browses, approves, HTTPS"| sys
  dev -->|"R2 ingest and eval commands, HTTP and CLI"| sys
  sys -->|"R3 chat and agent prompts, HTTPS via LiteLLM"| llm
  sys -->|"R4 embed chunks and questions, HTTPS"| emb
  sys -.->|"R5 rerank passages, HTTPS"| rr
  sys -.->|"R6 traces, OTLP over HTTP"| lf

  classDef app fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef sre fill:#dcfce7,stroke:#15803d,color:#111827
  classDef ai fill:#f3e8ff,stroke:#7e22ce,color:#111827
  classDef arch fill:#fef3c7,stroke:#b45309,color:#111827
  classDef neutral fill:#f3f4f6,stroke:#6b7280,color:#111827
  class sys app
  class llm,emb,rr ai
  class lf sre
  class user,dev neutral
```

**Caption.** Figure 10.1: the application is one system with two kinds of people and four outside services. Three of the services are models or model helpers (purple); Langfuse is for operators (green). Dotted arrows are optional.

| Element | Type | Domain | Description | Source |
| --- | --- | --- | --- | --- |
| CRM user | Person | neutral | Uses the web UI; no accounts today | 00.1 |
| Developer or owner | Person | neutral | Runs `just` commands for ingestion and evals | README; ADR 0006 |
| Customer Compass V3 | System | `[APP]` | The product | README |
| OpenRouter | External system | `[AI]` | Hosted free-tier chat models | ADR 0009, 0010 |
| Google embeddings | External system | `[AI]` | Embedding model, 768 numbers | arch; ADR 0044 |
| Rerank API | External system (optional) | `[AI]` | Off by default | ADR 0019 |
| Langfuse | External system (optional) | `[SRE]` | Self-hosted, compose profile `observability` | ADR 0022 |

| Relationship | Serves | Source |
| --- | --- | --- |
| R1 | FR-1 to FR-4, FR-7, FR-11 | api |
| R2 | FR-5, FR-13 | api; ADR 0006 |
| R3 | FR-2, FR-3, FR-7, FR-11 | ADR 0009 |
| R4 | FR-3, FR-5 | ADR 0044 |
| R5 | FR-6 | ADR 0019 |
| R6 | FR-14, NFR-11 | ADR 0022 |

---

## 10.2 Level 2: containers

`[ARCH]` **Level:** C4 level 2. **Audience:** Technical Architect, SRE, engineers. **Purpose:** the deployable units and data stores of the local Docker Compose setup, and how they talk. Neo4j and the Java tool server are optional.

```mermaid
flowchart LR
  user["Person: CRM user"]
  web["Container: Web UI<br/>React, Vite, TypeScript<br/>port 5173"]
  api["Container: API<br/>FastAPI, Python<br/>port 8001"]
  mcpf["Container: MCP server (Python)<br/>FastMCP, port 8002<br/>4 tools"]
  mcps["Container (optional): MCP server (Java)<br/>Spring Boot, port 8003<br/>4 tools"]
  pg[("Data store: Postgres 17<br/>CRM, tasks, audit, memory, checkpoints")]
  qd[("Data store: Qdrant<br/>document vectors")]
  neo[("Data store (optional): Neo4j 5.26<br/>knowledge graph")]
  lf["Container (optional): Langfuse<br/>trace viewer"]
  llm["External: OpenRouter"]
  emb["External: Google embeddings"]
  rr["External (optional): rerank API"]

  user -->|"R1 browser, HTTP"| web
  web -->|"R2 REST JSON /api/v1"| api
  api -->|"R3 tool calls, MCP streamable HTTP"| mcpf
  api -.->|"R4 tool calls, MCP streamable HTTP"| mcps
  mcps -.->|"R5 document search, POST /documents/search"| api
  api -->|"R6 SQL"| pg
  mcpf -->|"R7 SQL, shared CRM code"| pg
  mcps -.->|"R8 SQL, same tables"| pg
  api -->|"R9 vector and keyword search, HTTP"| qd
  mcpf -->|"R10 search, HTTP, shared retrieval code"| qd
  api -.->|"R11 graph query, Bolt"| neo
  api -.->|"R12 traces, OTLP over HTTP"| lf
  api -->|"R13 chat completions, HTTPS via LiteLLM"| llm
  api -->|"R14 embeddings, HTTPS"| emb
  api -.->|"R15 rerank, HTTPS"| rr

  classDef app fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef sre fill:#dcfce7,stroke:#15803d,color:#111827
  classDef ai fill:#f3e8ff,stroke:#7e22ce,color:#111827
  classDef arch fill:#fef3c7,stroke:#b45309,color:#111827
  classDef neutral fill:#f3f4f6,stroke:#6b7280,color:#111827
  class web,pg app
  class api,mcpf,mcps arch
  class qd,neo,llm,emb,rr ai
  class lf sre
  class user neutral
```

**Caption.** Figure 10.2: the API is the hub. Tools live in separate MCP containers that share one contract. Postgres holds relational data (including the pause state of the approval agent); Qdrant holds document vectors; everything model-related is outside the machine.

| Element | Type | Domain | Description | Source |
| --- | --- | --- | --- | --- |
| Web UI | Container | `[APP]` | Dashboard and chat; one page per route, hooks and API wrappers | arch; docs/fe |
| API | Container | `[ARCH]` | Routes, guardrails, gateway, retrieval, agents (see 10.3, 10.4) | arch |
| MCP server (Python) | Container | `[ARCH]` | Service `mcp-fastmcp`, uses the API image, same CRM and retrieval code | ADR 0015 |
| MCP server (Java) | Container, optional | `[ARCH]` | Service `mcp-spring`, profile `java`; asks the API for document search | ADR 0016 |
| Postgres | Data store | `[APP]` | CRM tables, tasks, audit logs, conversations, checkpoints | arch; ADR 0018, 0036 |
| Qdrant | Data store | `[AI]` | Chunk vectors (dense and keyword), one collection per knowledge base | ADR 0019, 0029 |
| Neo4j | Data store, optional | `[AI]` | Graph RAG, compose profile `graph` | ADR 0049 |
| Langfuse | Container, optional | `[SRE]` | Web, worker, its own databases; compose profile `observability` | ADR 0022 |
| OpenRouter, Google embeddings, rerank API | External | `[AI]` | As in 10.1 | 10.1 |

| Relationship | Serves | Source |
| --- | --- | --- |
| R1, R2 | FR-1 to FR-4, FR-7, FR-11, FR-12 | arch; api |
| R3, R4 | FR-7, FR-8, FR-19; NFR-12 | ADR 0015, 0016; contract |
| R5 | FR-7 | ADR 0016; api |
| R6, R7, R8 | FR-1, FR-8, FR-10, FR-11, FR-17 | arch; ADR 0016 |
| R9, R10 | FR-3, FR-5, FR-6, FR-15 | ADR 0019, 0029 |
| R11 | FR-20 | ADR 0049 |
| R12 | FR-14, NFR-11 | ADR 0022 |
| R13, R14 | FR-2, FR-3, FR-5; NFR-1 | ADR 0009, 0044 |
| R15 | FR-6 | ADR 0019 |

Omitted to keep the picture readable: the Python MCP server also calls the embeddings service through the shared retrieval code (ADR 0015 decision 1); the comparison-lab backends (FR-18) are separate services on ports 19101 and up (E5 guide) and are not part of the application containers; Java API edition is a separate repository.

---

## 10.3 Level 3: components of the API, chat path

`[ARCH]` **Level:** C4 level 3, container "API". **Audience:** engineers, Technical Architect. **Purpose:** the building blocks a plain chat request passes through (general, RAG, CRM, tools). Agents are in 10.4.

```mermaid
flowchart TB
  mw["Component: Request middleware<br/>request id, root trace span"]
  rt["Component: Chat routes<br/>/chat, /chat/rag, /chat/crm, /chat/tools"]
  mem["Component: Conversation memory<br/>window, time limit, caps (E4)"]
  gd["Component: Guardrails<br/>prompt guard, output guard, audit,<br/>optional classifier and PII guard"]
  crm["Component: CRM router and queries<br/>facts, documents or both"]
  rag["Component: Retrieval<br/>embed, hybrid search, floor 0.60"]
  gw["Component: LLM gateway<br/>fallback chain, retries, usage"]
  mcc["Component: MCP client and tool schemas<br/>bounded tool loop"]
  pg[("Postgres")]
  qd[("Qdrant")]
  llm["External: OpenRouter"]
  mcp["Container: MCP servers"]

  mw -->|"R1 in-process call, ASGI"| rt
  rt -->|"R2 load and store history, in-process"| mem
  mem -->|"R3 SQL"| pg
  rt -->|"R4 scan input, chunks, tool results, output, in-process"| gd
  rt -->|"R5 pick facts or documents, in-process"| crm
  crm -->|"R6 SQL"| pg
  rt -->|"R7 retrieve chunks, in-process"| rag
  rag -->|"R8 dense and keyword search, HTTP"| qd
  rt -->|"R9 generate(), in-process"| gw
  gw -->|"R10 chat completions, HTTPS via LiteLLM"| llm
  rt -->|"R11 tool loop, in-process"| mcc
  mcc -->|"R12 tool calls, MCP streamable HTTP"| mcp

  classDef app fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef sre fill:#dcfce7,stroke:#15803d,color:#111827
  classDef ai fill:#f3e8ff,stroke:#7e22ce,color:#111827
  classDef arch fill:#fef3c7,stroke:#b45309,color:#111827
  classDef neutral fill:#f3f4f6,stroke:#6b7280,color:#111827
  class rt,crm,mem,pg app
  class mw sre
  class gd,rag,gw,qd,llm ai
  class mcc,mcp arch
```

**Caption.** Figure 10.3: the chat routes orchestrate small components. Every model call goes through one gateway; every piece of untrusted text goes through the guardrails; retrieval is the only path to Qdrant for chat.

| Element | Type | Domain | Description | Source |
| --- | --- | --- | --- | --- |
| Request middleware | Component | `[SRE]` | Gives each request an id (also the trace id) and opens the root span; response header `X-Request-ID` | api, Conventions; ADR 0022 |
| Chat routes | Component | `[APP]` | Four chat endpoints; `/chat/multi` is in the same family (E1) | api; ext |
| Conversation memory | Component | `[APP]` | Optional `conversationId`; 20-message window, 16,000-character budget, 24 h, 1,000 cap | ADR 0036 |
| Guardrails | Component | `[AI]` | Rules, output guard, security audit log; optional classifier; optional PII guard | api; ADR 0024 |
| CRM router and queries | Component | `[APP]` | Keyword classifier choosing CRM facts, documents or both; company-scoped retrieval | arch |
| Retrieval | Component | `[AI]` | Embeds the question, searches, applies the similarity floor and the optional reranker | ADR 0019, 0031 |
| LLM gateway | Component | `[AI]` | One `generate()`; ordered chain, 429 handling, retries, cool-down, usage object | ADR 0009 |
| MCP client and tool schemas | Component | `[ARCH]` | Native tool calling with Pydantic schemas; at most 4 iterations and 4 calls per reply; `confirm` never offered to the model | ADR 0014 |
| Postgres, Qdrant, OpenRouter, MCP servers | External to the API | as 10.2 | | 10.2 |

| Relationship | Serves | Source |
| --- | --- | --- |
| R1 | FR-14; NFR-11 | ADR 0022 |
| R2, R3 | FR-17; NFR-15 | ADR 0036 |
| R4 | FR-9; NFR-5 | api; ADR 0024 |
| R5, R6 | FR-4 | arch |
| R7, R8 | FR-3, FR-6; NFR-7 | ADR 0019 |
| R9, R10 | FR-2, FR-12; NFR-1, NFR-2 | ADR 0009 |
| R11, R12 | FR-7, FR-8; NFR-4 | ADR 0014, 0015 |

Omitted: embeddings call to Google from Retrieval (see 10.2 R14); tracing module and configuration module (cross-cutting); multi-source, graph and image routes (E1, E7, E8) reuse Retrieval and Guardrails.

---

## 10.4 Level 3: components of the API, agent path

`[ARCH]` **Level:** C4 level 3, container "API". **Audience:** engineers, AI owner. **Purpose:** how the account follow-up agent and the supervisor reach the approval gate and the only write.

```mermaid
flowchart TB
  rt["Component: Agent routes<br/>/agent/recommend, /confirm, /supervise"]
  ag["Component: Account review graph<br/>classify to draft (part 1)"]
  sv["Component: Supervised graph<br/>supervisor and five specialists (E3)"]
  ap["Component: Approval graph<br/>human_approval then write (part 2)"]
  lim["Component: Run limits and trace<br/>steps 8, 180 s, 1 revision"]
  gd["Component: Guardrails"]
  gw["Component: LLM gateway"]
  rag["Component: Retrieval"]
  tt["Component: Task tool<br/>create_followup_task, audited"]
  pg[("Postgres<br/>checkpoints, tasks, audit")]
  llm["External: OpenRouter"]

  rt -->|"R1 run part 1, in-process"| ag
  rt -->|"R2 run supervised team, in-process"| sv
  ag -->|"R3 hand state under derived thread id, in-process"| ap
  sv -->|"R4 same gate after completion, in-process"| ap
  rt -->|"R5 confirm resumes the pause, in-process"| ap
  ap -->|"R6 save and load pause state, SQL"| pg
  ap -->|"R7 write after approval, in-process"| tt
  tt -->|"R8 insert task and audit row, SQL"| pg
  ag -->|"R9 budget and timeout, in-process"| lim
  sv -->|"R10 turn limit and budget, in-process"| lim
  ag -->|"R11 scan text, in-process"| gd
  ag -->|"R12 generate(), in-process"| gw
  gw -->|"R13 chat completions, HTTPS via LiteLLM"| llm
  sv -->|"R14 researcher searches all knowledge bases, in-process"| rag

  classDef app fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef sre fill:#dcfce7,stroke:#15803d,color:#111827
  classDef ai fill:#f3e8ff,stroke:#7e22ce,color:#111827
  classDef arch fill:#fef3c7,stroke:#b45309,color:#111827
  classDef neutral fill:#f3f4f6,stroke:#6b7280,color:#111827
  class rt,tt,pg app
  class ag,sv,gd,gw,rag,llm ai
  class ap,lim arch
```

**Caption.** Figure 10.4: both the fixed pipeline and the supervisor end at the same approval graph; only that graph reaches the task tool. Limits wrap the run in code, not in the model.

| Element | Type | Domain | Description | Source |
| --- | --- | --- | --- | --- |
| Agent routes | Component | `[APP]` | The three agent endpoints | api; ext |
| Account review graph | Component | `[AI]` | Nodes classify, evidence, documents, analyze, review (one revision loop), draft; never writes | ADR 0018 |
| Supervised graph | Component | `[AI]` | Supervisor plus crm_facts, researcher, analyst, reviewer, drafter; allowed lists computed in code; answer team for plain questions | ADR 0033, 0034 |
| Approval graph | Component | `[ARCH]` | `human_approval` with `interrupt()`, then `write`; state saved in Postgres; thread id is a hash of company name and note | ADR 0018 amendment |
| Run limits and trace | Component | `[ARCH]` | Step budget, timeout, revision cap, supervisor turn cap; the trace shown in the UI also becomes spans | ADR 0012, 0033, 0022 |
| Guardrails, LLM gateway, Retrieval | Component | `[AI]` | As in 10.3 | 10.3 |
| Task tool | Component | `[APP]` | The Stage 9 tool that creates the task; every call audited | api |
| Postgres | Data store | `[APP]` | Checkpoint tables are library-created (ADR 0018); other tables as 10.2 | ADR 0018 |

| Relationship | Serves | Source |
| --- | --- | --- |
| R1, R9, R11, R12, R13 | FR-11, FR-9, FR-2; NFR-3 | ADR 0012, 0018 |
| R2, R4, R10, R14 | FR-16, FR-15; NFR-3 | ADR 0033, 0034 |
| R3, R5, R6 | FR-11; NFR-4, NFR-18 | ADR 0018 |
| R7, R8 | FR-8, FR-10; NFR-4 | api; ADR 0014 |

Omitted: the supervisor's own model calls and guard calls (same gateway and guardrails as the account graph); the multi-source and Graph RAG graphs (ADR 0030, 0049), which have no approval gate.

## Assumptions and open questions

- Assumption: the container list reflects the Compose setup described in the README and ADRs; ports are as stated there. The comparison lab, Java API edition and CI services are intentionally not drawn.
- Assumption: R5 to R8 follow the documents; the exact database access library per container is `TBD`.
- Open: the supervised graph (R4) reaches the same gate according to the E3 text in [python-extensions](../../python-extensions.md); how its thread id is derived is `TBD`.
- Open: should the comparison lab get its own container view, or stay out of the architecture set?

Before sharing: confidentiality check, review assumptions, confirm classification label.
