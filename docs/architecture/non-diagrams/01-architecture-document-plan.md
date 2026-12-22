# 01 Architecture document plan (the decision file)

Classification: Private – Draft · Version 0.1 · Applies to: V2 baseline, Stages 0 to 5, Extensions E1, E3 to E8 · Audience: owner, Technical Architect, SRE, Security, AI owner, Product

`[ARCH]` This file decides **which architecture documents this project needs**, from the frozen specification ([00](00-specification-frozen.md), section 00.9 "Spec traits"), before anyone draws anything. Part A is the reusable rule table. Part B applies it to this project. Part C lists supporting documents that are only mentioned. Part D says what this pull request wrote and what it deferred.

> **Why this matters:** drawing every possible diagram wastes time and goes stale. Choosing documents from the spec, with a reason each, means each document earns its place and the owner can challenge the decision instead of the drawing.

Owners: **TA** Technical Architect, **SRE**, **Sec** Security, **AI** AI owner, **Prod** Product.

## Part A. Decision rules (reusable for any project)

| # | Spec trait (00.9) | Triggers this document | Form | Default owner |
| --- | --- | --- | --- | --- |
| A1 | Any product with users or outside systems | C4 level 1 context | Diagram | TA |
| A2 | More than one deployable unit or data store | C4 level 2 containers | Diagram | TA |
| A3 | A container with many internal parts that people will change | C4 level 3 components (for that container only) | Diagram | TA |
| A4 | Flows that cross three or more containers, or have a failure or guard path | Sequence diagrams (the few most important flows) | Diagram | TA |
| A5 | Stateful lifecycles with defined states (runs, approvals, jobs) | State machines (only states the spec defines) | Diagram | TA |
| A6 | Persistent data store | Logical data model | Diagram | TA |
| A7 | Handles personal data | PII register inside the data model, plus data classification and retention | Diagram plus non-diagram | Sec |
| A8 | Has AI components, untrusted text reaching models, or tools with side effects | AI threat model (prompt injection, data leakage, tool abuse) | Non-diagram | Sec with AI |
| A9 | Trust boundaries that a reviewer must see (user, model provider, tool server, databases) | Data flow diagram for the threat model | Diagram | Sec |
| A10 | Deployed to a shared or production environment | Deployment view | Diagram | TA with SRE |
| A11 | Deployed, or promises availability | SLO and SLI sheet; runbooks; DR plan; observability design | Non-diagram | SRE |
| A12 | Paid or metered external services, or scale targets | Capacity and cost plan | Non-diagram | TA with SRE |
| A13 | Any quality attribute that shapes design | NFR sheet | Non-diagram | TA |
| A14 | Model, prompt or judge versions that affect results | Evaluation and quality plan; model and prompt registry | Non-diagram | AI |
| A15 | Public API, or an API shared by more than one implementation | API contract summary | Non-diagram | TA |
| A16 | Events, queues or async messaging | Event contract summary | Non-diagram | TA |
| A17 | More than one environment | Release and environment plan | Non-diagram | SRE |
| A18 | Decisions that outlive a meeting | ADR set with an index | Non-diagram | TA |
| A19 | More than one version or stage in flight | Version table by stage and a document index | Non-diagram | TA |
| A20 | Several requirements and several documents | Traceability matrix (requirement to document) | Non-diagram | TA |
| A21 | External dependencies or free-tier limits that can break the product | Risk register | Non-diagram | Prod with TA |
| A22 | Any new term or notation | Conventions and glossary | Non-diagram | TA |

## Part B. Decision for this project

Legend: **Required now** / **Required later** (with trigger) / **Not needed** (with reason). "Trait" refers to 00.9. "Doc" is the number reserved in the INDEX; numbers are never reused.

| Candidate | Decision | Trait that justifies it | Doc | Note |
| --- | --- | --- | --- | --- |
| Frozen specification | Required now | Input to every rule | 00 | Written |
| This plan | Required now | A19, A20 | 01 | Written |
| NFR sheet | Required now | A13: many quality attributes, targets mostly TBD | 02 | Written |
| Conventions and colour legend | Required now | A22: owner asked for colour code and numbering | 03 | Written |
| C4 L1 context | Required now | A1: outside providers (OpenRouter, Google, optional Langfuse, Neo4j) | 10.1 | Written |
| C4 L2 containers | Required now | A2: web, API, two MCP servers, Postgres, Qdrant, optional services | 10.2 | Written |
| C4 L3 components, main API container | Required now | A3: the API holds routes, gateway, retrieval, guards, agent graphs | 10.3 | Written |
| C4 L3 for the MCP servers and the web app | Required later (trigger: a change that touches them, or a new MCP capability review) | A3 | 16 (reserved) | The web layering is already in docs/fe; MCP servers are small and held by the shared contract |
| Sequence diagrams | Required now | A4: RAG with guard path, tool calling, agent approval, multi-source or supervisor | 11 | Written (four flows) |
| State machines | Required now | A5: agent run with pause and resume, tool task, ingestion run, conversation | 12 | Written; only documented states |
| Data model and PII register | Required now | A6, A7: Postgres, Qdrant, Neo4j; contacts and free text | 13 | Written; columns TBD |
| AI threat model (text) | Required now | A8: prompt injection through documents and tool results; tool with a write | 04 | Written |
| Data classification and retention | Required now | A7: personal data (synthetic), conversations, audit logs | 05 | Written |
| Threat model data flow diagram | Required later (trigger: owner review of 04 accepts the trust boundaries, or Stage 6.1 auth starts) | A9 | 14 (reserved) | 04 holds a boundary table meanwhile |
| Deployment view | Not needed now (reason: not deployed; the local Compose topology is covered by 10.2). Required later (trigger: first hosted environment) | A10 | 15 (reserved) | |
| Evaluation and quality plan | Required now, deferred in this PR (reason: PR limited to two supporting documents; ADR 0006, 0023, 0024, 0025 and the Stage 5 guide hold the content meanwhile) | A14: AI components | 06 (reserved) | See Part D |
| Model and prompt registry | Required later (trigger: Stage 7 adds agents, or the judge or default model changes again) | A14 | 21 (reserved) | `docs/agent-models.md` and `models.yaml` partly cover it |
| SLO and SLI sheet | Required later (trigger: first hosted environment or a user outside the owner) | A11 | 07 (reserved) | NFR-9 and NFR-18 have no target yet |
| Runbooks | Required later (trigger: hosting). Local run and troubleshooting guides exist | A11 | 08 (reserved) | docs/troubleshooting.md, docs/acceptance-runbook.md are local guides |
| Observability design | Required later (trigger: hosting). ADR 0022 and the Stage 5 guide cover tracing | A11 | 20 (reserved) | |
| Capacity and cost plan | Required later (trigger: leaving free tiers or hosting) | A12 | 09 (reserved) | Free tier limits are in ADR 0023 |
| Disaster recovery plan | Not needed now (reason: not deployed; data is synthetic and rebuilt from migrations and sample files per README). Required later (trigger: data that cannot be regenerated) | A11 | 23 (reserved) | |
| Release and environment plan | Not needed now (reason: one environment, local; ADR 0004 covers image release). Required later (trigger: a second environment) | A17 | 22 (reserved) | |
| API contract summary | Not needed (reason: docs/api-reference.md and contracts/mcp-tools.json already are the contract; summarising would duplicate). Required later (trigger: public exposure or a second consumer beyond the web app and Java edition) | A15 | none | |
| Event contract summary | Not needed (reason: no events or queues are documented) | A16 | none | |
| ADR set and index | Not needed (reason: exists: docs/adr with 50 records and an index). The plan cites it | A18 | none | |
| Glossary | Not needed (reason: docs/ai-terms.md exists; tags are defined in 03) | A22 | none | |
| Risk register | Required later (trigger: Stage 6 auth or hosting). The roadmap "Risks" table covers the interim | A21 | 24 (reserved) | |
| Traceability matrix | Required now | A20 | INDEX section | Written as a table in the INDEX (FR to document) rather than a separate file |
| Version table by stage | Required now | A19 | INDEX section | Written |
| Heavyweight UML (class, use-case, activity) | Not needed (reason: the owner asked not to consider obsolete UML-style concepts; C4, sequence, state and ER cover the questions) | none | none | |

## Part C. Supporting non-diagram documents, mentioned only (not written here)

| Document | Owner | Status | Trigger or note |
| --- | --- | --- | --- |
| SLO and SLI sheet | SRE | Planned (07) | First hosted environment |
| Runbooks (incident, restore, rotate keys) | SRE | Planned (08) | Hosting; today only local troubleshooting exists |
| Observability design (logs, metrics, traces, alerts) | SRE | Planned (20) | Hosting; builds on ADR 0022 |
| Capacity and cost plan | SRE with TA | Planned (09) | Leaving free tiers |
| Release and environment plan | SRE | Planned (22) | Second environment |
| Disaster recovery plan | SRE | Planned (23) | Non-regenerable data |
| Evaluation and quality plan | AI | Planned (06), next in line | Consolidates ADR 0006, 0023, 0024, 0025, 0032, 0035 |
| Model and prompt registry | AI | Planned (21) | More agents or model changes |
| Access control design (authentication, per-tool permission) | Sec | Planned, no number yet | Stage 6.1 |
| Vulnerability management and secret handling | Sec | Exists in part (SECURITY.md, ADR 0003) | Extend when hosted |
| Acceptance criteria and product roadmap | Prod | Exists (docs/roadmap.md, stage exit criteria) | Link, do not duplicate |
| Risk register | Prod with TA | Planned (24) | Stage 6 or hosting |

## Part D. What this pull request wrote

| Required now | Written? | Reason if deferred |
| --- | --- | --- |
| 00 Frozen specification | Yes | |
| 01 This plan | Yes | |
| 02 NFR sheet | Yes | |
| 03 Conventions and colour legend | Yes | |
| 04 AI threat model | Yes (one of two allowed supporting documents) | |
| 05 Data classification and retention | Yes (second allowed supporting document) | |
| 10 C4 context, container, component | Yes | |
| 11 Sequence diagrams | Yes | |
| 12 State machines | Yes | |
| 13 Data model with PII | Yes | |
| 06 Evaluation and quality plan | No | Limit of two additional supporting documents; ADRs cover the content meanwhile; first in line for the next PR |
| INDEX with version table and traceability | Yes | |

No diagram document that Part B marks "Required now" was dropped. Diagram documents marked "Required later" (14, 15, 16) were not created.

## Assumptions and open questions

- Assumption: the owner wants a small set of documents that a reviewer can read in one sitting, not full coverage.
- Assumption: "owner" columns are roles, not named people; real names `TBD`.
- Open: should 06 (evaluation plan) replace 05 in the next round if the owner cares more about AI quality than data handling?
- Open: is a hosted deployment planned? Every "Required later" row on operations depends on that answer.
- Open: should the threat model DFD (14) be promoted to "Required now" after the first review of 04?

Before sharing: confidentiality check, review assumptions, confirm classification label.
