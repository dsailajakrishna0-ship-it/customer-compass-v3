# 02 Non-functional requirements (NFR) sheet

Classification: Private – Draft · Version 0.1 · Applies to: V2 baseline, Stages 0 to 5, Extensions E1, E3 to E8 · Audience: Technical Architect, SRE, Security, AI owner

`[ARCH]` Quality attributes with an ID, a target **only where a document states one**, the mechanism the ADRs choose, how it would be measured, and an evidence status. Source short names are defined in [00-specification-frozen.md](00-specification-frozen.md).

**Evidence status values.**

| Status | Meaning |
| --- | --- |
| Specified | A spec or ADR says the mechanism or target exists. Nothing is claimed about whether it works. |
| Reported | A repository document reports a measured or tested result; the document is cited as "as reported in". |
| Not measured | No document reports a result. |

"Demonstrated" is never used here. **Nothing was re-run for this document**: no test, eval, build or service was started, and no result was verified against code.

> **Why this matters:** a target without a measurement is a wish, and a measurement without a target is trivia. This sheet shows which NFRs have neither yet.

## 02.1 NFR table

| ID | Quality attribute | Target (only if documented) | Mechanism (ADR) | How it would be measured | Evidence status |
| --- | --- | --- | --- | --- | --- |
| NFR-1 | Reliability of model calls | `TBD` success rate. Defaults: timeout 60 s, 2 retries, cool-down 30 s (settings named in ADR 0009) | Ordered fallback chain; 429 moves on at once; timeout or 5xx retries then moves on; cool-down bench (ADR 0009) | Forced-failure tests; share of requests with `usage.fallbackUsed`; failure rate per model | Specified. The roadmap lists a forced-429 test as the 1.2 exit criterion and marks Stage 1 Done (as reported in roadmap); not re-run |
| NFR-2 | Graceful failure | No target | Chat routes answer `503` with a reason when the model or embeddings are unavailable (ADR 0017 decision 4); one safe error that lists models tried, never keys (ADR 0009); ingestion embeds first, replaces the old index only afterwards (ADR 0044) | Contract tests for failure; fault injection on Qdrant, model and embeddings | Specified; contract tests exist per ADR 0017 (as reported there); not re-run |
| NFR-3 | Bounded agent behaviour | 8 steps, 180 s, 1 revision (`AGENT_MAX_STEPS`, `AGENT_TIMEOUT_SECONDS`, `AGENT_MAX_REVISIONS`); supervisor 10 turns (ADR 0033) | Limits in code; LangGraph recursion limit only a backstop (ADR 0018) | `just measure-limits` reports p50, p90, max wall time (ADR 0012) | Specified. ADR 0012 says numbers are provisional and the hosted-model measurement is "Not done" |
| NFR-4 | Safe writes | A write happens only after explicit user confirmation | `confirm` not in the model's schema; set from the user's message (ADR 0014); only `/agent/confirm` writes (api) | Test that no task row exists without confirmation (the agent eval checks this, ADR 0006) | Specified; eval check described in ADR 0006; not re-run |
| NFR-5 | Prompt-injection resistance | No target stated. As reported in ADR 0024 (74 prompts, 44 attacks): rules detect 11/44 with 4/30 false positives; LLM classifier 25/44 with 3/30; rules plus classifier 29/44 with 5/30 | Rule guard on by default; optional classifier; untrusted-context wrapper; output guard (api, Guardrail object; ADR 0024) | `just eval-guards` replay against `guards-v1.json` (ADR 0024) | Reported (ADR 0024, measured 2026-11-13). Default rules catch a minority of the attacks in that set; no target says that is acceptable |
| NFR-6 | Privacy of content | No real personal data; content not logged or traced by default | Synthetic data only (SECURITY.md); `TRACING_CAPTURE_CONTENT=false` default (ADR 0022); message content never logged (ADR 0036); secrets as `SecretStr` (ADR 0008); optional PII redaction (ADR 0024) | Log and trace inspection; PII eval set of 32 texts (ADR 0024) | Reported (ADR 0024, measured 2026-11-13): Presidio found PII in 19 of 20 texts with no false positives on 12 clean texts or on the 30 benign prompts; the rule guard found 0 of 20. Presidio is optional and off by default, so the default configuration does not redact personal data |
| NFR-7 | Retrieval quality | Tolerance against baseline: 0.02 for retrieval, 0.2 for model-dependent suites, 0 for the deterministic guard (ADR 0006) | Recall@k and MRR scored without a judge model (ADR 0006); similarity floor 0.60 (ADR 0031) | `just eval`, `just eval-hybrid` | Reported: V2-seed Gemini recall@1 0.84, @3 0.99, @5 0.99, MRR 1.00 on an older 16-file corpus; the local comparison model scored recall@3 0.986, MRR 0.972 on 42 questions (ADR 0021). Current default model on the current corpus: Not measured in the documents read |
| NFR-8 | Answer quality (judged) | `TBD` | Four DeepEval metrics, pinned judge model, record and replay (ADR 0023) | `just eval-judged` | Reported, small: the Stage 5 guide shows faithfulness 1.000, answer relevancy 1.000, context precision 1.000, context recall 0.750 for the recorded cases (as reported in docs/stages/05-observability-and-evals.md; ADR 0023 says 2 cases recorded, 3 waiting). Too few cases to generalise |
| NFR-9 | Latency | `TBD`. Telemetry exists per call (`usage.latencyMs`) | Gateway timeout and retries; no streaming (ADR 0011, with revisit triggers) | `usage.latencyMs`; `just measure-limits` | V2 agent mean about 41 s per case on a local CPU model (as reported in ADR 0012, not comparable). Hosted models: Not measured |
| NFR-10 | Cost | Free tiers only (roadmap). Free models about 50 requests a day in total (ADR 0023) | `estimatedCost` in `usage`; cheap paid model only for recordings: about US$0.006 for the guard comparison (as reported in ADR 0024) | `usage.estimatedCost`; provider dashboards | Reported for two recordings; run cost of the application: Not measured |
| NFR-11 | Observability | Every response has `X-Request-ID`; tracing off by default | Request id is the trace id; OpenTelemetry to Langfuse; export in a background thread with a 5 s timeout; tracing never breaks a request (ADR 0022) | Trace completeness check; the tracing test suite (34 tests in-memory, as reported in the Stage 5 guide) | Specified; tests reported in the Stage 5 guide; not re-run |
| NFR-12 | Contract stability | 26 API contract tests and the MCP contract stay unchanged across ports and extensions (ADR 0017; `port`; `contract`) | Contract tests at the HTTP edge; `contracts/mcp-tools.json` checked against both servers (ADR 0015) | `just test-contract`, `just mcp-contract` | Specified; CI runs the MCP check against both containers (as reported in contracts/README.md); not re-run |
| NFR-13 | Supply-chain hygiene | CI must be green to merge; HIGH and CRITICAL fixed findings fail a release | gitleaks, pip-audit, Trivy, Dependabot, pinned images (ADR 0003, ADR 0004) | CI results | Specified; results Not measured here |
| NFR-14 | Reproducible evaluation | CI uses no network and no keys for replays | Record-and-replay caches for judged evals, guards, agentic retrieval, multi-source and supervisor comparisons (ADR 0023, 0024, 0025, 0032, 0035) | Replay tables compared with committed baselines | Specified. Some recordings are pending (E3.3 supervisor recording, ADR 0035; judged cases, ADR 0023) |
| NFR-15 | Data retention and growth bounds | Conversations: 24 h after last use, 1,000 cap, 200 messages each (ADR 0036). Checkpoints: no clean-up (ADR 0018 consequences). Others `TBD` | Bounds in code per ADR 0036; security audit retention setting (ADR 0022) | Table row counts over time | Specified for memory; unbounded growth acknowledged for checkpoints (ADR 0018) |
| NFR-16 | Access control | None today: no accounts; a conversation id is the only access control (ADR 0036; api) | Authentication planned (roadmap Stage 6.1) | Planned authorisation tests (roadmap exit criterion) | Specified as absent; planned work Not started |
| NFR-17 | Capacity and scalability | `TBD` | One API process and one MCP session per request are the documented design (ADR 0015 notes a pool as a possible next step) | Load test; none planned in the docs | Not measured |
| NFR-18 | Availability and recovery | `TBD`; the app is not deployed (SECURITY.md) | Health check includes Postgres (api); checkpoint survives API restart (ADR 0018) | Not applicable until deployed | Not measured |
| NFR-19 | Portability across editions | Same contract on the Python and Java editions | Contract rule (`port`); shared MCP contract (ADR 0015, ADR 0016) | Contract suite on each edition | Specified; Java parity for Stages 0 to 4 reported in `port` (2026-11-13) |

> **Why this matters:** the two biggest gaps for an AI product are right here: no latency or availability target (NFR-9, NFR-18) and a default guard that is cheap but catches few attacks (NFR-5). Both are honest findings, not invented ones.

## 02.2 NFR to document map

| NFR | Document that explains how it is met |
| --- | --- |
| NFR-1, NFR-2 | [10 C4](../diagrams/10-c4-context-container-component.md), [11 sequences](../diagrams/11-sequence-diagrams.md) |
| NFR-3, NFR-4 | [11 sequences](../diagrams/11-sequence-diagrams.md), [12 state machines](../diagrams/12-state-machines.md) |
| NFR-5, NFR-6 | [04 AI threat model](04-ai-threat-model.md), [05 data classification](05-data-classification-and-retention.md), [13 data model](../diagrams/13-data-model-with-pii.md) |
| NFR-15, NFR-16 | [05 data classification](05-data-classification-and-retention.md) |
| NFR-7, NFR-8, NFR-14 | Planned: evaluation and quality plan (see [plan](01-architecture-document-plan.md), Part B) |
| NFR-9, NFR-10, NFR-11, NFR-17, NFR-18 | Planned: SLO sheet, capacity and cost plan, observability design |

## Assumptions and open questions

- Assumption: ADR "Consequences" and "Results" sections are reports; they are cited as such and not re-checked.
- Open: what latency is acceptable per route (chat, RAG, agent)? The agent ceiling of 180 s is a safety rule, not a user target.
- Open: is a guard detection rate of 25 percent for the default rules acceptable for a demo, and what is the target for a pilot?
- Open: which NFRs matter once the app is hosted (availability, backup, data residency)?

Before sharing: confidentiality check, review assumptions, confirm classification label.
