# 04 AI threat model (text)

Classification: Private – Draft · Version 0.1 · Applies to: V2 baseline, Stages 0 to 5, Extensions E1, E3 to E8 · Audience: Security, Technical Architect, AI owner

`[AI]` A threat model for a RAG, tool-calling and agent application, written from the specification and the ADRs. It lists what could go wrong, the control each document says exists, and what is **not** covered. It is a proposal for review. **No code or test was read or run**: "control" means "a document says this control exists", not "verified to work". Short source names are defined in [00](00-specification-frozen.md).

> **Why this matters:** the app mixes untrusted text (documents, notes, emails) with a model that can call tools and, with approval, create a task. That mix is where AI products are hurt most. Writing the threats down shows which defences are real and which gaps remain.

## 04.1 Method and scope

- **Style:** assets, trust boundaries, threats grouped by STRIDE-like questions (spoofing, tampering, disclosure, denial, escalation) plus LLM-specific categories (prompt injection, data leakage through model or index, tool abuse, excessive agency, model supply).
- **Scope:** the Python edition and its two MCP servers, local Docker Compose use with synthetic data. Out of scope: hosting, network edge, the Java application (sibling).
- **Severity:** a proposal only. Impact is rated for a hosted version with real data (H high, M medium, L low); for today's local synthetic use every impact is lower and noted as such.

## 04.2 Assets

| ID | Asset | Why it matters |
| --- | --- | --- |
| AS-1 | CRM records (companies, contacts, deals, interactions) | Business data; contacts are personal data (synthetic today) |
| AS-2 | Document corpus and its vectors (Qdrant), graph (Neo4j), captions | Source of grounded answers; may carry planted instructions |
| AS-3 | Task table and the approval gate | The only write path an agent can reach |
| AS-4 | Conversation history (E4) | Free user text; id is the only access control |
| AS-5 | Audit logs (tool, security) | Evidence of what happened; excerpts contain text |
| AS-6 | Secrets (OpenRouter, Google, optional rerank, Langfuse keys) | Cost and misuse |
| AS-7 | System prompts and guard rules | Leaking them helps attackers |
| AS-8 | Eval baselines and caches | Trust in "no regression" claims |

## 04.3 Trust boundaries

| ID | Boundary | Crossing | Source |
| --- | --- | --- | --- |
| TB-1 | Browser to API | HTTP JSON, no authentication today | api; roadmap Stage 6 |
| TB-2 | API to model providers (OpenRouter, Google, optional rerank) | HTTPS to third parties; prompts and chunks leave the machine | ADR 0009, ADR 0010 |
| TB-3 | API to MCP tool servers (Python, Java) | MCP over HTTP; host allowlist | ADR 0015 |
| TB-4 | Java MCP server to API document search | HTTP to `POST /documents/search` | ADR 0016; api |
| TB-5 | API to Postgres, Qdrant, optional Neo4j | Internal network of Compose | arch |
| TB-6 | Untrusted text to model context | Documents, tool results, interactions, pasted emails, picture content | ADR 0025; roadmap Risks |
| TB-7 | API to Langfuse (optional) | OTLP over HTTP with keys | ADR 0022 |

## 04.4 Threats, controls, gaps

Status words describe what documents say: **Control specified**, **Partly covered**, **Gap**.

### Prompt injection and untrusted text

| ID | Threat | Entry | Control (source) | Status and gap |
| --- | --- | --- | --- | --- |
| T-1 | Direct injection in the user's message overrides instructions | TB-1, TB-6 | Rule guard redacts known phrases, request still proceeds; optional LLM classifier; `guardrail` object shown (api, Guardrail object; ADR 0024) | Partly covered. As reported in ADR 0024 the default rules detect 11 of 44 attacks; classifier 25 of 44. Paraphrase, other languages, role-play are the misses |
| T-2 | Indirect injection planted in a document or CRM interaction | TB-6 | Every retrieved chunk scanned, redacted and wrapped as untrusted context (api; ADR 0025 decision 6) | Partly covered, same detection limit as T-1; citations show the original text, so a reviewer can see it (api) |
| T-3 | Injection in a tool result | TB-3, TB-6 | Tool output scanned and wrapped as untrusted (ADR 0014 consequences) | Partly covered |
| T-4 | Injection through checking prompts of agentic retrieval | TB-6 | Passages guarded and wrapped before a checking model sees them; the reply is only parsed; checks fail open (ADR 0025) | Control specified |
| T-5 | Injection in a picture (text in an image) | TB-6 | Untrusted-text rules for captions and the second look; limits on what is read (roadmap E8; ADR 0050) | Partly covered; not measured with a real model (roadmap) |
| T-6 | Injection into the graph through entity extraction | TB-6 | Fixed schema with strict mode, one fixed read-only query, fail-open (ADR 0049; roadmap E7) | Partly covered; not measured with a real model |
| T-7 | Supervisor or router model steered into an unwanted choice | TB-6 | Allowed lists computed in code; limits in code; router failure falls back to search everything (ADR 0033, ADR 0030) | Control specified |

### Data leakage

| ID | Threat | Entry | Control (source) | Status and gap |
| --- | --- | --- | --- | --- |
| T-8 | Cross-company leak in CRM-scoped answers | TB-5 | Retrieval scoped by company in a Qdrant payload filter (arch); output guard pattern `cross_customer_leak` (api) | Partly covered; no test result read here |
| T-9 | System prompt or guard rules revealed | TB-1 | Output guard redacts `system_prompt_leak`; `jailbreak_compliance` (api) | Partly covered |
| T-10 | Conversation read by someone who learns or guesses the id | TB-1 | Random UUID v4; id is the only control; delete route; 24 h expiry (ADR 0036) | Gap by design: no accounts. Any id holder can read, extend, delete. Acceptable only for local synthetic use |
| T-11 | Content in logs and traces | TB-7 | Content never logged; tracing off by default; content capture a second switch; secret-like attribute names dropped; text cut to 200 characters (ADR 0022, ADR 0036) | Control specified |
| T-12 | Personal data sent to third-party model providers | TB-2 | Synthetic data only (SECURITY.md); optional Presidio redaction before rules and classifier (ADR 0024) | Gap for real data: default `PII_MODE=off`; providers' retention and training terms are `TBD` |
| T-13 | Audit excerpts expose stored text | TB-5 | Security audit retention setting (ADR 0022); the guardrail field records entity type and count, never the value, for PII (ADR 0024) | Partly covered; excerpt content policy `TBD` |
| T-14 | Secrets leaked in repo, logs or errors | TB-5 | `SecretStr`; one safe error without keys; gitleaks in CI; rotate any pasted key (ADR 0008, ADR 0009, ADR 0003; roadmap) | Control specified |

### Tool abuse and excessive agency

| ID | Threat | Entry | Control (source) | Status and gap |
| --- | --- | --- | --- | --- |
| T-15 | Model creates a task without the user agreeing | TB-3 | `confirm` is not in the model's schema; set from the user's own latest message; a model that sends it gets an error (ADR 0014) | Control specified |
| T-16 | Model calls tools with malformed or extra arguments | TB-3 | Pydantic schemas with extra fields forbidden and length limits; invalid calls become error results; 4 iterations and 4 calls per reply, then a forced text answer (ADR 0014) | Control specified |
| T-17 | Agent loops or runs too long | TB-1 | 8 steps, 180 s, 1 revision; supervisor 10 turns (ADR 0012, ADR 0033) | Control specified; numbers provisional (ADR 0012) |
| T-18 | Agent writes outside the gate | TB-3 | `/agent/recommend` never writes; only `/agent/confirm` creates a task, audited (api; ADR 0018) | Control specified |
| T-19 | An edited note bypasses the paused run | TB-1 | If the paused run is not found, `/confirm` writes directly, "exactly as today" (ADR 0018 decision 5) | Residual: the confirm endpoint is a plain write endpoint for any caller; no authentication (T-22) |
| T-20 | Generated tools expose write actions | TB-3 | Allowlist, reads only, separate off-by-default server, stale check (roadmap E6; ADR 0046) | Control specified |
| T-21 | DNS rebinding against the MCP server | TB-3 | Host allowlist; unknown host gets 421 (ADR 0015 decision 6) | Control specified |

### Access, availability, supply

| ID | Threat | Entry | Control (source) | Status and gap |
| --- | --- | --- | --- | --- |
| T-22 | Unauthenticated use of every route | TB-1 | None today; authentication and per-tool permissions planned (roadmap 6.1) | **Gap.** Acceptable only because it is local and not deployed |
| T-23 | Unauthenticated document search used by the Java server | TB-4 | Same API, no extra control documented | Gap if the API is exposed beyond the Compose network |
| T-24 | Denial of wallet or of free-tier quota | TB-2 | Free tiers only; fallback chain; cool-down; no per-caller rate limit documented (ADR 0009, ADR 0023) | Gap: no per-caller limit; `TBD` |
| T-25 | Model supply: a provider changes or removes a free model; model tampering | TB-2 | Ordered chain and last-known-good list; pinned judge model and prompt version (roadmap Risks; ADR 0023) | Partly covered |
| T-26 | Poisoned eval cache or baseline gives false confidence | TB-5 | Cache keyed by hash of model, prompt version and prompt; replay never falls back to live; baselines committed and reviewed (ADR 0023) | Partly covered |
| T-27 | Dependency or image vulnerability | TB-5 | Dependabot, pip-audit, Trivy, pinned images (ADR 0003, ADR 0004) | Control specified; results not read |
| T-28 | Malicious or oversized upload and file reads | TB-5 | Metadata sidecar required; image size and page limits; image reads only inside the configured folder (ADR 0020; roadmap E8 settings) | Partly covered; no upload route yet (Stage 8 planned) |

> **Why this matters:** the table shows the shape of the risk: injection and leakage have partial controls that depend on detection, while writes and loops have hard controls in code. Authentication is the missing piece for any hosted version.

## 04.5 Residual risk summary (proposal)

1. **Highest for a hosted version:** T-22 (no authentication), T-10 (conversation id as only control), T-12 (personal data to providers with `PII_MODE=off`).
2. **Detection-dependent:** T-1 to T-3. The architecture does not rely on detection alone for writes, which is the right design choice: T-15 and T-18 are structural.
3. **Unmeasured:** T-5 and T-6 (not measured with a real model, per roadmap).
4. **Next artefacts:** a data flow diagram of TB-1 to TB-7 (planned 14) and an evaluation plan that turns the guard numbers into targets (planned 06).

## Assumptions and open questions

- Assumption: the threat list is from documents; some threats may exist that only the code shows.
- Open: what is the acceptable detection rate for the default guard before any real data is used?
- Open: which model providers would a hosted version use, and what are their data-retention terms?
- Open: is the confirm endpoint allowed to write without a paused run in a hosted version (T-19)?

Before sharing: confidentiality check, review assumptions, confirm classification label.
