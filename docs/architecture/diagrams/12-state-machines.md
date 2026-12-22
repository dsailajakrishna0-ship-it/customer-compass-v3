# 12 State machines

Classification: Private – Draft · Version 0.1 · Applies to: Stages 0 to 5, Extensions E3, E4, E5 · Audience: Technical Architect, engineers, AI owner, SRE

`[ARCH]` Lifecycles whose states are **named in the specification or ADRs**. If a state is not in a document it is left out and listed at the end. Built from [docs/api-reference.md](../../api-reference.md) and the ADRs; no code was read. Requirement IDs: [00](../non-diagrams/00-specification-frozen.md), [02](../non-diagrams/02-nfr-sheet.md).

> **Why this matters:** a state machine answers "what can happen next, and what can never happen?". For this product the important "never" is: no task is written before a person confirms.

**Legend (all diagrams).** Rounded boxes are states; arrows are events with a short label; `[*]` is start or end. Colours: purple `[AI]`, amber `[ARCH]`, blue `[APP]`, green `[SRE]`, grey for failure and end states with no single domain. Status words in code font are values the API returns.

---

## 12.1 Account follow-up agent run (recommend, pause, confirm)

`[AI]` **Purpose:** the life of one agent run from request to task or decline. **Audience:** Technical Architect, AI owner, Security. **Serves:** FR-11, FR-8; NFR-3, NFR-4.

```mermaid
stateDiagram-v2
  [*] --> Received: POST /agent/recommend
  Received --> Direct: simple question, route direct
  Received --> Running: follow-up analysis
  Running --> CompanyNotFound: company_not_found
  Running --> BudgetExceeded: budget_exceeded, 8 steps
  Running --> TimedOut: timed_out, 180 s
  Running --> AwaitingApproval: completed, state saved at interrupt
  AwaitingApproval --> TaskCreated: confirm true, task written and audited
  AwaitingApproval --> Declined: confirm false, nothing written
  Direct --> [*]
  CompanyNotFound --> [*]
  BudgetExceeded --> [*]
  TimedOut --> [*]
  TaskCreated --> [*]
  Declined --> [*]

  classDef ai fill:#f3e8ff,stroke:#7e22ce,color:#111827
  classDef arch fill:#fef3c7,stroke:#b45309,color:#111827
  classDef app fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef neutral fill:#f3f4f6,stroke:#6b7280,color:#111827
  class Received,Direct,Running ai
  class AwaitingApproval arch
  class TaskCreated,Declined app
  class CompanyNotFound,BudgetExceeded,TimedOut neutral
```

**Caption.** Figure 12.1: only `AwaitingApproval` leads to a write, and only through `confirm true`. The three failure end states return a message and a partial trace and write nothing.

| State | Meaning | Source |
| --- | --- | --- |
| Received, Direct | The route classifies the message; a simple question gets `route: direct` | api, `/agent/recommend` |
| Running | The graph runs; one review revision is allowed (`AGENT_MAX_REVISIONS`) | api; ADR 0012; ADR 0018 |
| CompanyNotFound, BudgetExceeded, TimedOut | The three non-completed `status` values | api |
| AwaitingApproval | API status `completed`; the run is paused at `interrupt()`, saved in Postgres | ADR 0018 |
| TaskCreated | `/agent/confirm` with `confirm: true`: resumed write, or a direct write if no paused run is found (restart or edited note) | api; ADR 0018 decision 5 |
| Declined | `confirm: false` records a decline and creates nothing | api, `/agent/confirm` |

The supervised variant (E3, `POST /agent/supervise`) shares these end states, adds `answered` for plain questions (no task, no gate), and waits at the same gate (python-extensions, E3; ADR 0034). What happens to the saved pause after a decline is `TBD`.

---

## 12.2 Tool call audit status (`create_followup_task` and read tools)

`[ARCH]` **Purpose:** the statuses recorded in the tool audit log for each tool call, showing the two-step write. **Audience:** Security, Technical Architect. **Serves:** FR-8, FR-10; NFR-4.

```mermaid
stateDiagram-v2
  [*] --> Requested: model asks for a tool
  Requested --> Executed: read tool succeeds
  Requested --> Proposed: create_followup_task with confirm false
  Requested --> Confirmed: create_followup_task with confirm true
  Requested --> Error: company not found or tool error
  Proposed --> Confirmed: user confirms in a later message, new call
  Executed --> [*]
  Confirmed --> [*]
  Error --> [*]

  classDef arch fill:#fef3c7,stroke:#b45309,color:#111827
  classDef app fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef neutral fill:#f3f4f6,stroke:#6b7280,color:#111827
  class Requested,Proposed arch
  class Executed,Confirmed app
  class Error neutral
```

**Caption.** Figure 12.2: each call writes one audit row; the status is per row. A proposal changes nothing; a task exists only after a call with `confirm` true, which the system derives from the user's own message.

| State | Meaning | Source |
| --- | --- | --- |
| Executed | Read tools finished | api, tool-audit-log |
| Proposed, Confirmed | The two-step flow of `create_followup_task`; Confirmed means a row was written to `tasks` | api; ADR 0014 |
| Error | For example company not found | api |

The task row's own `status` shows `open` in the API example; other values are `TBD`.

---

## 12.3 Document ingestion run

`[AI]` **Purpose:** the phases of `POST /documents/ingest`, showing that the old index is replaced only after embedding succeeded. **Audience:** SRE, Technical Architect. **Serves:** FR-5; NFR-2.

```mermaid
stateDiagram-v2
  [*] --> ReadAndEmbed: POST /documents/ingest
  ReadAndEmbed --> Replace: all chunks embedded in batches of 100
  ReadAndEmbed --> Failed: embedding error, previous index untouched
  Replace --> Completed: rows and collection rebuilt
  Replace --> Failed: error while replacing
  Completed --> [*]: 200 status completed
  Failed --> [*]: 502 or 500, run recorded as failed

  classDef ai fill:#f3e8ff,stroke:#7e22ce,color:#111827
  classDef sre fill:#dcfce7,stroke:#15803d,color:#111827
  classDef neutral fill:#f3f4f6,stroke:#6b7280,color:#111827
  class ReadAndEmbed,Replace ai
  class Completed sre
  class Failed neutral
```

**Caption.** Figure 12.3: phase one is read-only, so a failed embedding call leaves the existing searchable index as it was. The recorded run status is `completed` or `failed`.

| State | Meaning | Source |
| --- | --- | --- |
| ReadAndEmbed | Phase 1: cut every document into chunks and embed all of them, read-only | ADR 0044 decision 3 |
| Replace | Phase 2: truncate rows, recreate the collection, insert, upsert | ADR 0044 decision 3 |
| Completed, Failed | Run `status` values; 502 when the run did not complete, 500 when the call itself raised | api, documents sections |

Not defined in any document, so left out: an in-progress status value in the run table, retry behaviour, and the state of the index after a failure inside Replace (`TBD`).

---

## 12.4 Conversation (E4)

`[APP]` **Purpose:** the life of a server-side conversation: created, used, expired, deleted. **Audience:** Security, SRE, engineers. **Serves:** FR-17; NFR-15, NFR-16.

```mermaid
stateDiagram-v2
  [*] --> Active: POST /conversations, 201
  Active --> Active: chat turn stored, expiry extended
  Active --> Active: GET, expiry not extended
  Active --> Expired: 24 hours without use
  Expired --> Deleted: touched, or cleaned when another is created
  Active --> Deleted: DELETE, 204
  Active --> Deleted: least recently used, cap 1000 reached
  Deleted --> [*]

  classDef app fill:#dbeafe,stroke:#1d4ed8,color:#111827
  classDef sre fill:#dcfce7,stroke:#15803d,color:#111827
  classDef neutral fill:#f3f4f6,stroke:#6b7280,color:#111827
  class Active app
  class Expired sre
  class Deleted neutral
```

**Caption.** Figure 12.4: expiry is measured from the last use; reading does not extend it; an expired or deleted conversation answers 404. Only the unguessable id protects a conversation.

| State | Meaning | Source |
| --- | --- | --- |
| Active | Stored window of at most 20 messages and 16,000 characters is used; at most 200 stored messages | ADR 0036 decisions 4, 4a |
| Expired | `MEMORY_TTL_HOURS` (default 24) after last use | ADR 0036 decision 9 |
| Deleted | Explicit delete, clean-up of expired ones, or eviction at the cap `MEMORY_MAX_CONVERSATIONS` (1,000) | ADR 0036 decisions 8, 9 |

---

## 12.5 Comparison-lab agent run (E5.5)

`[AI]` **Purpose:** the status values of the lab's approval-pause agent, which keeps its pause in memory (not durable). **Audience:** AI owner, engineers. **Serves:** FR-18.

```mermaid
stateDiagram-v2
  [*] --> AwaitingApproval: POST /agent/start
  AwaitingApproval --> Completed: resume with approve true, dry run only
  AwaitingApproval --> Declined: resume with approve false
  Completed --> [*]
  Declined --> [*]

  classDef ai fill:#f3e8ff,stroke:#7e22ce,color:#111827
  classDef arch fill:#fef3c7,stroke:#b45309,color:#111827
  classDef app fill:#dbeafe,stroke:#1d4ed8,color:#111827
  class AwaitingApproval arch
  class Completed,Declined ai
```

**Caption.** Figure 12.5: the lab's states match the application's gate in spirit, but the pause is lost on restart and the action is a dry run. A second answer to a finished run is a 409; an unknown run is a 404 (ADR 0041).

| State | Source |
| --- | --- |
| `awaiting_approval`, `completed`, `declined` | ADR 0041 decision 1 |

## Left out on purpose (no state named in a document)

- Knowledge-base ingestion lifecycle beyond the single-run behaviour in 12.3 (ADR 0029 describes no separate states).
- Graph RAG and image-search step results (`ok`, `empty`, `unavailable`, `skipped`): these are per-request result flags, not lifecycles.
- MCP server reachability (a probe result, not a lifecycle).
- Release and deployment pipelines (no document defines states).
- Supervisor turn-by-turn states: the allowed-list logic is described in ADR 0033 but is a decision procedure, not a documented state set.

## Assumptions and open questions

- Assumption: the API status `completed` of `/agent/recommend` corresponds to the paused state described in ADR 0018.
- Assumption: ingestion has no stored "running" status because none is documented.
- Open: lifecycle of a checkpoint after confirm or decline (clean-up is deferred per ADR 0018).
- Open: should task status have a lifecycle beyond `open`?

Before sharing: confidentiality check, review assumptions, confirm classification label.
