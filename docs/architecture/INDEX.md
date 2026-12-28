# Architecture documents: index

Classification: Private – Draft · Version 0.1 · Applies to: V2 baseline, Stages 0 to 5, Extensions E1, E3 to E8 · Audience: owner, Technical Architect, SRE, Security, AI owner, Product

`[ARCH]` The catalogue of every architecture document for Customer Compass V3 (Python edition): what is **written**, what is **planned**, and what is only **mentioned** for other owners. The decision about which documents are needed is in [01 plan](non-diagrams/01-architecture-document-plan.md); the frozen specification it works from is [00](non-diagrams/00-specification-frozen.md). Layout: `non-diagrams/` (text and tables) and `diagrams/` (Mermaid inside Markdown).

> **Why this matters:** one page that says what exists, what does not, and who owns the rest keeps the set honest. If a document is not listed here, it is not part of the set.

**Tags:** `[APP]` business, `[SRE]` operations, `[AI]` AI, `[ARCH]` structure. Colours and rules: [03](non-diagrams/03-conventions-and-colour-legend.md).

Editable draw.io copies of the Mermaid diagrams: [drawio/README.md](drawio/README.md).

## 1. Written in this release (version 0.1)

| No. | Document | Tag | Owner | Folder | What it is |
| --- | --- | --- | --- | --- | --- |
| 00 | [Frozen specification](non-diagrams/00-specification-frozen.md) | `[ARCH]` | TA | non-diagrams | Purpose, scope, FR-1 to FR-22, data, constraints, lineage, spec traits |
| 01 | [Architecture document plan](non-diagrams/01-architecture-document-plan.md) | `[ARCH]` | TA | non-diagrams | Decision rules and the decision for this project |
| 02 | [NFR sheet](non-diagrams/02-nfr-sheet.md) | `[ARCH]` | TA | non-diagrams | NFR-1 to NFR-19 with targets only where documented, and evidence status |
| 03 | [Conventions and colour legend](non-diagrams/03-conventions-and-colour-legend.md) | `[ARCH]` | TA | non-diagrams | Tags, colours, numbering, header rule, notation policy |
| 04 | [AI threat model](non-diagrams/04-ai-threat-model.md) | `[AI]` | Sec with AI | non-diagrams | Assets, trust boundaries, threats T-1 to T-28 with controls and gaps |
| 05 | [Data classification and retention](non-diagrams/05-data-classification-and-retention.md) | `[SRE]` | Sec with SRE | non-diagrams | Classes, retention rules stated and missing, where data leaves the system |
| 10 | [C4 context, container, component](diagrams/10-c4-context-container-component.md) | `[ARCH]` | TA | diagrams | 10.1 context, 10.2 containers, 10.3 chat components, 10.4 agent components |
| 11 | [Sequence diagrams](diagrams/11-sequence-diagrams.md) | `[ARCH]` | TA | diagrams | 11.1 RAG chat, 11.2 tool calling, 11.3 agent approve or confirm, 11.4 multi-source |
| 12 | [State machines](diagrams/12-state-machines.md) | `[ARCH]` | TA | diagrams | 12.1 agent run, 12.2 tool audit status, 12.3 ingestion, 12.4 conversation, 12.5 lab agent |
| 13 | [Data model with PII](diagrams/13-data-model-with-pii.md) | `[APP]` | TA with Sec | diagrams | 13.1 logical ERD, 13.2 other stores, 13.3 PII register |

## 2. Planned (decided in the plan, not written)

Numbers are reserved and never reused. "Trigger" is the event that makes the document worth writing.

| No. | Document | Tag | Owner | Trigger |
| --- | --- | --- | --- | --- |
| 06 | Evaluation and quality plan | `[AI]` | AI | Required now, deferred; first in line for the next release |
| 07 | SLO and SLI sheet | `[SRE]` | SRE | First hosted environment or an outside user |
| 08 | Runbooks | `[SRE]` | SRE | Hosting |
| 09 | Capacity and cost plan | `[SRE]` | TA with SRE | Leaving free tiers or hosting |
| 14 | Threat model data flow diagram | `[AI]` | Sec | Owner accepts the boundaries in 04, or Stage 6.1 starts |
| 15 | Deployment view | `[ARCH]` | TA with SRE | First hosted environment |
| 16 | C4 level 3 for the MCP servers and the web app | `[ARCH]` | TA | A change touching them |
| 20 | Observability design | `[SRE]` | SRE | Hosting |
| 21 | Model and prompt registry | `[AI]` | AI | Stage 7 agents or another model change |
| 22 | Release and environment plan | `[SRE]` | SRE | A second environment |
| 23 | Disaster recovery plan | `[SRE]` | SRE | Data that cannot be regenerated |
| 24 | Risk register | `[ARCH]` | Prod with TA | Stage 6 or hosting |

## 3. Mentioned only, by owner

| Owner | Documents | Where they live today |
| --- | --- | --- |
| SRE | SLO sheet, runbooks, observability, capacity, release, DR (rows above) | Local guides: [troubleshooting](../troubleshooting.md), [acceptance runbook](../acceptance-runbook.md), [ADR 0022](../adr/0022-tracing-with-opentelemetry-and-langfuse.md), [ADR 0004](../adr/0004-release-and-image-publishing.md) |
| Security | Access control design (Stage 6.1); vulnerability and secret handling | [SECURITY.md](../../SECURITY.md), [ADR 0003](../adr/0003-ci-and-supply-chain-checks.md) |
| AI | Evaluation plan, model and prompt registry | [ADR 0006](../adr/0006-evaluation-baseline.md), [ADR 0023](../adr/0023-judged-evals-with-deepeval.md), [ADR 0024](../adr/0024-guard-comparison-and-pii.md), [agent-models](../agent-models.md) |
| Product | Acceptance criteria, roadmap | [roadmap](../roadmap.md) |

## 4. Existing documents this set builds on (not duplicated)

[architecture.md](../architecture.md) (V2-era overview, still the narrative), [api-reference.md](../api-reference.md) and [contracts/](../../contracts/README.md) (the API and tool contracts), [ADRs](../adr/README.md) (50 decision records), [tech-stack.md](../tech-stack.md), [stage guides](../stages/README.md), [docs/fe](../fe/fe-architecture-overview.md) (web layering), and the older diagram sources in [docs/diagrams](../diagrams/) (history and teaching diagrams in a different style; not part of this set).

## 5. Version table by stage

Which documents each stage or extension changes. A new stage adds a minor version to the documents it touches and a row to the change log below.

| Stage | What it adds (source) | Documents affected |
| --- | --- | --- |
| V2 baseline | Hand-built CRM, RAG, tools, guardrails, agent (roadmap; architecture.md) | 00 (lineage), 10.2, 11.1 to 11.3, 12.1, 12.2, 13.1 |
| Stage 0 Foundation | Tooling, CI, CD, migrations, eval baseline, doc track | 00, 02 (NFR-12 to NFR-14), 03 |
| Stage 1 Model layer | LiteLLM gateway, cloud-only (ADR 0008 to 0012) | 10.3 (gateway), 11.1, 02 (NFR-1, NFR-2, NFR-9, NFR-10) |
| Stage 2 Tools and MCP | Native tool calling, MCP over HTTP, Java server (ADR 0014 to 0017) | 10.2, 10.3, 11.2, 12.2, 04 (T-15 to T-21) |
| Stage 3 LangGraph port | Graph agent, Postgres pause (ADR 0018) | 10.4, 11.3, 12.1, 13.2, 02 (NFR-3, NFR-18) |
| Stage 4 Retrieval upgrade | Hybrid, reranker, multi-format, embedding models (ADR 0019 to 0021) | 10.3, 11.1, 12.3, 13.1 (chunk fields), 02 (NFR-7) |
| Stage 5 Observability and evals | Tracing, judged evals, guard comparison, agentic retrieval (ADR 0022 to 0028) | 10.2 (Langfuse), 02 (NFR-5, NFR-7, NFR-8, NFR-11, NFR-14), 04, 05 |
| E1 Multi-source RAG | Knowledge bases, strategies (ADR 0029 to 0032) | 11.4, 10.4 (R14), 13.2 |
| E3 Supervisor | Supervisor and answer team (ADR 0033 to 0035) | 10.4, 12.1 |
| E4 Conversation memory | Server-side history (ADR 0036) | 10.3, 12.4, 13.1, 05 |
| E5 Comparison lab | Seven topics built with frameworks (ADR 0037 to 0043) | 12.5; lab backends not drawn |
| E6 MCP capabilities | Resources, prompts, generated tools (ADR 0046, 0047) | 10.2, 04 (T-20) |
| E7 Graph RAG | Optional Neo4j layer (ADR 0049) | 10.2, 13.2, 04 (T-6) |
| E8 Multimodal RAG | Optional captions and vision look (ADR 0050) | 13.2, 04 (T-5) |
| Stages 6 to 9 (planned) | CRM modules and auth, more agents, features, close-out | Will change 00, 04 (T-22), 05, 13; may promote 14 and 24 |

E2 does not appear in the Python documents (recorded as a spec gap in 00).

## 6. Traceability: requirement to document

"Not drawn" means no diagram in this set shows it yet; it is not a claim that it is unimplemented.

| FR | Where it is covered |
| --- | --- |
| FR-1 | 10.2, 13.1 |
| FR-2 | 10.1, 10.3, 11.1 |
| FR-3 | 10.3, 11.1, 13.1 |
| FR-4 | 10.3 |
| FR-5 | 10.2, 12.3, 13.1 |
| FR-6 | 10.2, 10.3, 11.1, 11.4 |
| FR-7 | 10.2, 10.3, 11.2, 12.2 |
| FR-8 | 11.2, 11.3, 12.1, 12.2, 04 |
| FR-9 | 10.3, 11.1 to 11.4, 04 |
| FR-10 | 11.2, 12.2, 13.1 |
| FR-11 | 10.4, 11.3, 12.1 |
| FR-12 | 10.3, 11.1, 11.2 |
| FR-13 | Not drawn; planned 06 |
| FR-14 | 10.2, 10.3 |
| FR-15 | 10.4, 11.4, 13.2 |
| FR-16 | 10.4, 12.1 |
| FR-17 | 10.3, 12.4, 13.1 |
| FR-18 | 12.5; lab backends not drawn |
| FR-19 | 10.2, 04 |
| FR-20 | 10.2, 13.2, 04 |
| FR-21 | 13.2, 04; not drawn as a flow |
| FR-22 | Not drawn (catalogue, server listing, health) |

NFR coverage is in [02, section 02.2](non-diagrams/02-nfr-sheet.md).

## 7. Numbering rule

`NN` is a document, `NN.M` a section or diagram; numbers are never reused or renumbered; non-diagram documents start at 00, diagrams at 10; planned numbers are reserved above (06 to 09, 14 to 16, 20 to 24). Details: [03, section 03.3](non-diagrams/03-conventions-and-colour-legend.md).

## 8. Suggested next documents

1. **06 Evaluation and quality plan** (AI): turn the numbers in ADR 0006, 0023, 0024 into targets; the biggest open NFR gaps are NFR-5 and NFR-8.
2. **14 Threat model data flow diagram** (Security): after the owner reviews 04.
3. **07 SLO and SLI sheet** and **20 Observability design** (SRE): as soon as a hosted environment is planned.
4. Refresh `docs/architecture.md` (V2-era text) from these documents in a later PR; it was not changed here.

## 9. Change log

| Version | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-22 | First release: documents 00 to 05 and 10 to 13, this index |

## Assumptions and open questions

- Assumption: owners are roles (TA = Technical Architect), not named people; real names `TBD`.
- Open: confirm the classification label for the folder (header says Private – Draft).
- Open: should the old teaching diagrams in docs/diagrams be linked from here, or stay separate?

Before sharing: confidentiality check, review assumptions, confirm classification label.
