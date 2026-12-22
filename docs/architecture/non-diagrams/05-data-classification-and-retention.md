# 05 Data classification and retention

Classification: Private – Draft · Version 0.1 · Applies to: V2 baseline, Stages 0 to 5, Extensions E1, E3 to E8 · Audience: Security, Technical Architect, SRE, Product

`[SRE]` Proposes classification levels for each data kind and records the retention rules the documents state. The field-level PII register lives with the data model in [13](../diagrams/13-data-model-with-pii.md). Everything here is a proposal for review. All data today is **synthetic** (SECURITY.md; CONTRIBUTING.md item 7), so the classes describe what the data would be **if it were real**.

> **Why this matters:** retention and classification decide what a leak, a backup or a trace would cost. Writing them before hosting is cheap; discovering them afterwards is not.

## 05.1 Proposed classes

| Class | Meaning | Handling rule (proposal) |
| --- | --- | --- |
| C0 Public | Safe to publish | Repo docs, sample data that is synthetic and licensed for sharing |
| C1 Internal | Business data without personal data | Not sent to third parties without need |
| C2 Personal | Names, emails, job titles, free text about people | Minimise, redact before third-party calls when real |
| C3 Secret | Keys, tokens, passwords | Never in repo, logs or traces; rotate if exposed |

## 05.2 Data kinds, class and retention

"Stated" means a document gives the rule; otherwise `TBD`. Class is the proposal for real data.

| Data kind | Store | Class (if real) | Retention rule | Source |
| --- | --- | --- | --- | --- |
| Company, deal records | Postgres | C1 | `TBD` | api |
| Contact (name, title, email) | Postgres | C2 | `TBD` | api |
| Interaction summary | Postgres | C2 (free text) | `TBD` | api |
| Document files and chunks | Qdrant, source folder | C1, C2 if they name people | Rebuilt on each ingest (collection recreated) | ADR 0019 decision 3; ADR 0044 |
| Ingestion runs | Postgres | C1 | Last 10 shown; deletion rule `TBD` | api |
| Tasks | Postgres | C2 (free note) | `TBD` | api |
| Tool audit log | Postgres | C2 (arguments) | Kept as a record, `TBD` period | ADR 0022 decision 9 |
| Security audit log | Postgres | C2 (excerpts) | Setting `SECURITY_AUDIT_RETENTION_DAYS`; value `TBD` here | ADR 0022 decision 9 |
| Conversation and messages | Postgres | C2 | 24 h after last use (`MEMORY_TTL_HOURS`), cap 1,000 conversations, 200 stored messages each; guard-neutralised text stored; delete on request | ADR 0036 |
| Agent checkpoints | Postgres | C2 (drafted note, state) | No clean-up; grows slowly; clean-up deferred | ADR 0018 consequences |
| Knowledge-base chunks, graph, captions | Qdrant, Neo4j | As source documents | Rebuilt by ingest commands | ADR 0029, ADR 0049, ADR 0050 |
| Traces (optional) | Langfuse | Counts and names C1; text C2 only if capture is on | Langfuse setting `TBD`; a trace may be sampled or deleted, an audit row is kept | ADR 0022 decision 9 |
| Logs | Container logs | C1; content never logged | `TBD` | ADR 0008, ADR 0022, ADR 0036 |
| API keys and secrets | `.env`, environment | C3 | Rotate on exposure | SECURITY.md; ADR 0008 |
| Eval caches and recordings | Repo files | C1 (hashes and raw model replies; prompts not stored) | Committed | ADR 0023 |
| Eval run output | `evals/runs` (git-ignored) | C1, C2 if answers hold text | Local only | ADR 0023 |

## 05.3 Where data leaves the system

| Destination | What goes | Class | Control | Source |
| --- | --- | --- | --- | --- |
| OpenRouter models | Prompts: user text, chunks, tool results, history window | Up to C2 if real | Synthetic only; optional PII redaction; content not logged | ADR 0009, ADR 0024 |
| Google embeddings | Document chunks and questions | Up to C2 | Same | arch; ADR 0044 |
| Optional rerank API | Question and passages | Up to C2 | Optional, off by default | ADR 0019 |
| Langfuse (self-hosted) | Counts, names; text if capture on | C1 or C2 | Off by default; capture second switch | ADR 0022 |
| Judge model | Answers and context for scoring | C1 (synthetic) | Pinned model; cache stores hashes and replies | ADR 0023 |

## 05.4 Gaps and proposals

1. Retention for company, contact, interaction, task, tool audit, checkpoints, traces and logs is not stated: `TBD`.
2. Third-party provider retention and training terms are not in any document: `TBD` (see [04](04-ai-threat-model.md), T-12).
3. Proposal: before any real data, set `PII_MODE=redact` by default, add checkpoint clean-up, and add a delete-by-person procedure covering Postgres, Qdrant, Neo4j and traces.
4. Right-to-erasure is possible today only for conversations (delete route, ADR 0036); other stores have no per-person delete documented.

## Assumptions and open questions

- Assumption: C0 to C3 is enough for a project of this size; a company classification scheme would replace it.
- Open: the owner's own classification label for this repository's documents (header says Private – Draft).
- Open: who decides retention values, and how long should audit logs be kept in a hosted version?

Before sharing: confidentiality check, review assumptions, confirm classification label.
