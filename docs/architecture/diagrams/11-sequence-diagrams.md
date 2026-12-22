# 11 Sequence diagrams: the four most important flows

Classification: Private – Draft · Version 0.1 · Applies to: Stages 0 to 5, Extensions E1, E3, E4 · Audience: Technical Architect, engineers, AI owner, Security

`[ARCH]` Four flows named in the specification, each including its guard or failure path: 11.1 grounded RAG chat, 11.2 tool-calling chat over MCP, 11.3 agent recommend then approve or confirm with a durable pause, 11.4 multi-source query with routing. Built from [docs/architecture.md](../../architecture.md), [docs/api-reference.md](../../api-reference.md) and the ADRs. No code was read. Requirement IDs: [00](../non-diagrams/00-specification-frozen.md), [02](../non-diagrams/02-nfr-sheet.md).

> **Why this matters:** most real defects and security problems hide in the order of steps and in the "what if this fails" branch. These four flows are where this product's promises (grounded answers, safe tools, human approval) are kept or broken.

**Legend (all four).** Participant groups are coloured by domain: blue `[APP]`, green `[SRE]`, purple `[AI]`, amber `[ARCH]`. Solid arrow: call. Dashed arrow: reply. `alt`, `opt` and `loop` frames show choices, optional steps and repetition. Each message starts with `R<number>`; the table under each diagram maps it to FR or NFR IDs and sources. Protocols are in the message text.

---

## 11.1 Grounded RAG chat, with the guard path and the failure path

`[AI]` **Purpose:** how `POST /chat/rag` produces a cited answer, refuses when nothing relevant is found, neutralises injection text, and fails safely. **Audience:** Technical Architect, AI owner, Security.

```mermaid
sequenceDiagram
  box rgb(219,234,254) APP
    participant U as Web UI (container)
    participant DB as Postgres (data store)
  end
  box rgb(254,243,199) ARCH
    participant API as API chat route (component)
  end
  box rgb(243,232,255) AI
    participant G as Guardrails (component)
    participant R as Retrieval (component)
    participant E as Google embeddings (external)
    participant Q as Qdrant (data store)
    participant GW as LLM gateway (component)
    participant M as OpenRouter model (external)
  end

  U->>API: R1 POST /api/v1/chat/rag, JSON over HTTP
  API->>G: R2 scan user message, in-process
  G-->>API: cleaned text and guardrail result
  opt injection phrase found
    G->>DB: R3 insert security_audit_log row, SQL
  end
  API->>R: R4 retrieve(question), in-process
  R->>E: R5 embed question, HTTPS
  R->>Q: R6 dense and keyword search, HTTP
  Q-->>R: candidate chunks
  alt no chunk reaches the similarity floor 0.60
    R-->>API: no chunks
    API-->>U: R7 200 canned nothing-relevant answer, no model call
  else chunks found
    R-->>API: chunks with similarity
    API->>G: R8 scan each chunk, wrap as untrusted context
    API->>GW: R9 generate(prompt with numbered context), in-process
    loop ordered chain until one model answers
      GW->>M: R10 chat completion, HTTPS via LiteLLM
      M-->>GW: answer, or 429, timeout, 5xx
    end
    alt every model failed
      GW-->>API: unavailable error, no keys in text
      API-->>U: R11 503 with reason
    else answered
      GW-->>API: text and usage
      API->>G: R12 scan answer, output guard
      API-->>U: R13 200 message, citations, usage, guardrail
    end
  end
```

**Caption.** Figure 11.1: nothing reaches a model before the guard; a weak retrieval ends the request without a model call; a model outage ends in a 503 with a safe message. If embeddings are unavailable the route also answers 503 (ADR 0017 decision 4); that branch is not drawn.

| Message | Serves | Source |
| --- | --- | --- |
| R1, R13 | FR-3, FR-12 | api, `/chat/rag`, Usage object |
| R2, R3, R8, R12 | FR-9, FR-10; NFR-5 | api, Guardrail object |
| R4 to R6 | FR-3, FR-6; NFR-7 | ADR 0019; arch |
| R7 | FR-3; NFR-2 | arch, request flow step 3; ADR 0031 |
| R9, R10 | FR-2; NFR-1 | ADR 0009 |
| R11 | NFR-2 | ADR 0009; ADR 0017 |

---

## 11.2 Tool-calling chat over MCP, with the confirmation rule and the error path

`[ARCH]` **Purpose:** how the model uses tools, why it cannot confirm a write by itself, and what happens on bad input. **Audience:** Technical Architect, Security, AI owner.

```mermaid
sequenceDiagram
  box rgb(219,234,254) APP
    participant U as Web UI (container)
    participant DB as Postgres (data store)
  end
  box rgb(254,243,199) ARCH
    participant API as API tools route (component)
    participant S as MCP server (container)
  end
  box rgb(243,232,255) AI
    participant G as Guardrails (component)
    participant M as Chat model via gateway (external)
  end

  U->>API: R1 POST /api/v1/chat/tools with optional mcpServer, HTTP JSON
  API->>G: R2 scan user message, in-process
  API->>API: R3 set confirm true only if the user's own latest message confirms
  loop at most 4 iterations
    API->>M: R4 generate with tool schemas, HTTPS via LiteLLM
    M-->>API: text answer, or tool_calls
    alt tool call requested
      API->>API: R5 validate arguments against the Pydantic schema
      alt invalid, unknown, or confirm sent by the model
        API->>M: R6 error as tool result, model may correct itself
      else valid
        API->>S: R7 call tool, MCP streamable HTTP
        S->>DB: R8 SQL read, or insert task when confirmed
        S->>DB: R9 insert tool_audit_log row, status executed, proposed, confirmed or error
        S-->>API: result
        API->>G: R10 scan result, wrap as untrusted context
      end
    end
  end
  API->>M: R11 forced final text answer, tool_choice none, after the last iteration
  API-->>U: R12 200 message, toolsUsed, mcpServer, usage, guardrail
```

**Caption.** Figure 11.2: the write path is gated twice: the model cannot send `confirm`, and the system sets it from the user's own message. Invalid calls come back to the model as readable errors instead of failing the request. An unknown or unconfigured `mcpServer` is rejected with a 400 before this flow starts; what happens when a configured server is unreachable is `TBD` (no document says).

| Message | Serves | Source |
| --- | --- | --- |
| R1, R12 | FR-7, FR-12 | api, `/chat/tools` |
| R2, R10 | FR-9; NFR-5 | ADR 0014 consequences |
| R3, R5, R6 | FR-8; NFR-4 | ADR 0014 |
| R4, R11 | FR-7; NFR-3 (loop bound) | ADR 0014 |
| R7 | FR-7; NFR-12 | ADR 0015; contract |
| R8, R9 | FR-8, FR-10 | api, tool-audit-log |

---

## 11.3 Agent recommend, then approve or confirm, with a durable pause

`[AI]` **Purpose:** how the account follow-up agent reaches an approval gate that survives an API restart, and what happens at the gate. **Audience:** Technical Architect, AI owner, Security.

```mermaid
sequenceDiagram
  box rgb(219,234,254) APP
    participant U as Web UI (container)
    participant TT as Task tool (component)
    participant DB as Postgres (data store)
  end
  box rgb(254,243,199) ARCH
    participant API as Agent routes (component)
    participant AP as Approval graph (component)
  end
  box rgb(243,232,255) AI
    participant AG as Account review graph (component)
    participant M as Chat model via gateway (external)
  end

  U->>API: R1 POST /api/v1/agent/recommend, JSON over HTTP
  alt simple question
    API-->>U: R2 200 route direct with message
  else follow-up analysis
    API->>AG: R3 run part 1, limits 8 steps, 180 s, 1 revision
    loop evidence, analyst, reviewer, optional revision, drafter
      AG->>M: R4 generate, HTTPS via LiteLLM, text scanned first
    end
    alt company not found, budget exceeded, or timed out
      AG-->>API: status and partial trace
      API-->>U: R5 200 with that status and message
    else completed
      AG->>AP: R6 start part 2 under thread id from company and note
      AP->>DB: R7 save paused state at interrupt, SQL
      API-->>U: R8 200 completed with trace, evidence, recommendation, review, proposedTask
    end
  end
  Note over U,API: Nothing has been written. A person reads the proposal.
  U->>API: R9 POST /api/v1/agent/confirm with companyName, note, confirm
  alt confirm is false
    API-->>U: R10 200 decline recorded, no task created
  else confirm is true
    API->>AP: R11 derive the same thread id and look for the pause
    alt paused run found
      AP->>DB: R12 load saved state, SQL
      AP->>TT: R13 resume, write node creates the task
    else none found, after a restart without saved run or an edited note
      API->>TT: R14 direct write, same as before the port
    end
    TT->>DB: R15 insert task and tool_audit_log row, SQL
    API-->>U: R16 200 task created, or 404 if the company is not found
  end
```

**Caption.** Figure 11.3: the recommend call never writes; the confirm call is the only write path. The pause is saved in Postgres so it survives a restart; if it is gone, confirm still writes, which is why the confirm route needs authentication in any hosted version (see [04](../non-diagrams/04-ai-threat-model.md), T-19, T-22). The moment part 2 starts and saves its state is read from the ADR 0018 amendment ("only a run that reached the gate is worth keeping"); a reviewer should confirm it.

| Message | Serves | Source |
| --- | --- | --- |
| R1, R2, R5, R8 | FR-11 | api, `/agent/recommend` |
| R3, R4 | FR-11, FR-9; NFR-3 | ADR 0012 |
| R6, R7, R11, R12 | FR-11; NFR-18 | ADR 0018 |
| R9, R10, R16 | FR-11 | api, `/agent/confirm` |
| R13 to R15 | FR-8, FR-10; NFR-4 | api; ADR 0018 |

---

## 11.4 Multi-source question with routing (E1, strategy `route`)

`[AI]` **Purpose:** how a question is sent to the right knowledge base, and what happens when the router fails or finds nowhere to look. **Audience:** AI owner, Technical Architect.

```mermaid
sequenceDiagram
  box rgb(219,234,254) APP
    participant U as Web UI (container)
    participant DB as Postgres (data store)
  end
  box rgb(254,243,199) ARCH
    participant API as Multi-chat graph (component)
  end
  box rgb(243,232,255) AI
    participant G as Guardrails (component)
    participant GW as LLM gateway and OpenRouter (component and external)
    participant Q as Qdrant knowledge-base collections (data store)
  end

  U->>API: R1 POST /api/v1/chat/multi, strategy route, JSON over HTTP
  API->>G: R2 guard the question first, models see cleaned text
  opt injection phrase found
    G->>DB: R3 insert security_audit_log row, endpoint chat/multi, SQL
  end
  API->>GW: R4 router prompt with each knowledge base description, HTTPS via LiteLLM
  GW-->>API: JSON with knowledge_bases and reason
  alt reply unreadable or only unknown ids
    Note over API: falls back to searching every knowledge base, reason says so
  else explicit empty list
    API-->>U: R5 200 fixed could-not-find text, no search
  end
  loop each chosen knowledge base
    API->>Q: R6 retrieve in that collection, original question, own similarity floor, HTTP
  end
  API->>G: R7 scan chunks, wrap as untrusted
  API->>GW: R8 generate answer with numbered citations, HTTPS via LiteLLM
  GW-->>API: text and usage
  API->>G: R9 scan answer
  API-->>U: R10 200 message, citations with knowledgeBase, routing, usage, guardrail
```

**Caption.** Figure 11.4: a failed router never hides a corpus (it widens the search instead), and every chunk is scanned before a model sees it. The `all` and `agent` strategies differ only in how the search set is chosen (ADR 0030); the supervisor flow is described in ADR 0033 and not drawn here.

| Message | Serves | Source |
| --- | --- | --- |
| R1, R10 | FR-15, FR-12 | api; ADR 0030 decision 1 |
| R2, R3, R7, R9 | FR-9 | ADR 0030 decision 5 |
| R4 | FR-15 | ADR 0030 decision 2 |
| R5 | FR-15; NFR-2 | ADR 0030 decision 2 |
| R6 | FR-15, FR-6 | ADR 0029 decisions 1 to 3 |
| R8 | FR-2 | ADR 0030 |

## Assumptions and open questions

- Assumption: the retrieval order (embed, search, floor, scan) is as `architecture.md` and ADR 0025 describe; reranker and agentic checks are optional and not drawn.
- Assumption: Postgres audit insert happens in the guard (not the route); the documents say detections are stored but not which component writes.
- Open: behaviour when a configured MCP server is unreachable (11.2).
- Open: when exactly part 2 of the agent graph starts and saves state (11.3).
- Open: should a fifth diagram cover the supervisor flow (E3) or the conversation-memory turn (E4)?

Before sharing: confidentiality check, review assumptions, confirm classification label.
