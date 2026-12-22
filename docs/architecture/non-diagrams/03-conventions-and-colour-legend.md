# 03 Conventions and colour legend

Classification: Private – Draft · Version 0.1 · Applies to: all architecture documents under docs/architecture/ · Audience: authors and reviewers of architecture documents

`[ARCH]` The rules every architecture document follows, so the set stays consistent as stages and versions are added.

> **Why this matters:** a diagram with unexplained colours or a document with no version is hard to trust and impossible to keep current. These rules are small on purpose.

## 03.1 Domain tags and colours

Every element, heading and index row belongs to one of four domains. In prose and headings the domain is a text badge. In Mermaid diagrams it is a colour class.

| Tag | Domain | Meaning | Mermaid class | Fill | Stroke |
| --- | --- | --- | --- | --- | --- |
| `[APP]` | Application | Business domain: companies, deals, tasks, chat for the CRM user | `app` | `#dbeafe` | `#1d4ed8` |
| `[SRE]` | Operations | What an on-call person watches or acts on: health, audit logs, traces, limits, retention | `sre` | `#dcfce7` | `#15803d` |
| `[AI]` | AI | Models, agents, prompts, retrieval, guardrails, evaluation | `ai` | `#f3e8ff` | `#7e22ce` |
| `[ARCH]` | Architecture | Structural mechanisms and contracts: gateways, protocols, checkpoints, boundaries | `arch` | `#fef3c7` | `#b45309` |
| (none) | Neutral | External actors and things with no single domain | `neutral` | `#f3f4f6` | `#6b7280` |

Text colour is `#111827` everywhere. Copy this block into each diagram:

```text
classDef app fill:#dbeafe,stroke:#1d4ed8,color:#111827
classDef sre fill:#dcfce7,stroke:#15803d,color:#111827
classDef ai fill:#f3e8ff,stroke:#7e22ce,color:#111827
classDef arch fill:#fef3c7,stroke:#b45309,color:#111827
classDef neutral fill:#f3f4f6,stroke:#6b7280,color:#111827
```

**Choosing a domain.** Pick the question an element answers. "What does the business user see?" is APP. "What do I look at when something breaks?" is SRE. "Does it involve a model, prompt, retrieval or evaluation?" is AI. "Is it a rule that holds the structure together?" is ARCH. When two fit, choose the one that explains why the element exists (a guardrail protects the business but is an AI mechanism, so it is `[AI]`).

## 03.2 How this relates to the existing AI term colour code

The repository already marks AI words in prose with coloured squares: 🟪 concept, 🟦 framework or tool, 🟩 data store or service, 🟧 model ([docs/ai-terms.md](../../ai-terms.md), generated from `docs/ai-terms.yaml`; [ADR 0007](../../adr/0007-documentation-track.md)). These are **kept and not redefined**. They answer "what kind of AI word is this?" inside a sentence.

The new tags answer a different question: "which part of the system and which team is this about?" The two schemes are independent and never use the same marker.

| Existing term square (prose) | Typical new tag (structure) |
| --- | --- |
| 🟪 concept (RAG, guardrails, agent) | `[AI]` for the mechanism; `[ARCH]` when it is a structural rule (for example checkpointer, gateway) |
| 🟦 framework or tool (LangGraph, LiteLLM, MCP) | `[ARCH]` when it provides structure; `[AI]` when it runs a model workflow; `[SRE]` for Langfuse |
| 🟩 data store or service (Qdrant, OpenRouter, Neo4j) | `[AI]` (vector, graph, model provider) |
| 🟧 model (gemini-embedding-001, chat models) | `[AI]` |
| Unmarked ordinary software (Postgres, React, FastAPI) | `[APP]`, `[ARCH]` or `[SRE]` by role |

Rules: the architecture documents use **text badges, not coloured squares**. Do not add 🟪🟦🟩🟧 to these documents by hand. The A to Z marking script targets other documents and is not run on this folder; if a later change adds this folder to its target list, the existing marking would apply as it does elsewhere.

Colour is never the only carrier of meaning: each diagram element also names its type and domain in text.

## 03.3 Numbering and versions

| Level | Form | Example | Rule |
| --- | --- | --- | --- |
| Document | `NN` (file prefix) | `11-sequence-diagrams.md` | Never reused, never renumbered. Non-diagram files start at 00, diagram files at 10. |
| Section or diagram | `NN.M` | `11.2` = second diagram of document 11 | Never reused. A removed section keeps its number and is marked "withdrawn". |
| Version | `X.Y` in the header | `0.1` | Minor (Y) for edits to content; major (X) when a stage or extension changes what the document says. |
| Requirement | `FR-n`, `NFR-n` | `FR-11` | Defined only in documents 00 and 02. |
| Relationship in a diagram | `R1`, `R2` ... per diagram | `R3 -> FR-11` | Numbers restart per diagram and each traces to one or more FR or NFR. |

**Stage versioning.** Each document states "Applies to" using stage names: `V2 baseline`, `Stage 0` to `Stage 5`, `E1` to `E8` (the INDEX holds the stage-to-document table). When a later stage changes a document, add a new minor version and record it in the change log at the bottom of the INDEX. If a stage changes a document so much that the old picture is still needed (for example V3 against V2), add a new numbered document or section and keep the old one marked "Applies to V2 baseline".

## 03.4 Header and footer rule

Every document starts with:

`Classification: Private – Draft · Version X.Y · Applies to: <stages> · Audience: <readers>`

and ends with two blocks, in this order:

1. "Assumptions and open questions"
2. The line "Before sharing: confidentiality check, review assumptions, confirm classification label."

Each major section carries a short "Why this matters" note (one or two lines, plain words). Facts name their source (document and section). A fact that no document states is written `TBD` and goes to the gaps list. Numbers are never invented.

## 03.5 Notation policy

| Use | Notation | Diagram type in Mermaid |
| --- | --- | --- |
| Who uses the system and which outside systems it touches | C4-style context (level 1) | `flowchart` |
| Deployable units and datastores | C4-style container (level 2) | `flowchart` |
| Parts inside one container | C4-style component (level 3) | `flowchart` |
| Who talks to whom, in order, including the failure path | Sequence | `sequenceDiagram` |
| Lifecycles with defined states | State machine | `stateDiagram-v2` |
| Logical data and relationships | Entity relationship (ER) | `erDiagram` |
| Flow of data or control that is not a sequence | Flow | `flowchart` |

**Not used:** heavyweight UML (class, use-case, activity, component-UML, deployment-UML). The C4 style gives context, containers and components in plain boxes and arrows; sequence and state diagrams cover behaviour. This keeps the diagrams readable for a startup and cheap to keep current. (This replaces older UML habits; V2-era diagrams that use other styles are history, see the index.)

**Diagram rules.**

- State the level or purpose and the audience, then a legend, then a caption, for every diagram.
- Type and describe every element (for example "Container: FastAPI service").
- Label every arrow with the interaction and the protocol. Number relationships `R1`, `R2`, and trace them to FR or NFR.
- At most about 12 elements per diagram; split instead of cramming.
- Mermaid inside Markdown: GitHub renders it. [ADR 0007](../../adr/0007-documentation-track.md) prefers committed images because some viewers show raw Mermaid and GitHub's Mermaid version can lag; this folder deliberately uses Mermaid text for easy review and diffing, and that deviation is recorded in the PR description for the owner to confirm.
- Every Mermaid block was rendered with mermaid-cli before commit (see the PR description for the method).

## 03.6 Status words

Used in plans and indexes: **Required now**, **Required later (trigger)**, **Not needed (reason)**, **Written**, **Planned**, **Mentioned only**, **Withdrawn**.

## Assumptions and open questions

- Assumption: a Technical Architect owns this folder; SRE, Security, AI and Product own the "mentioned only" documents.
- Open: should the colour tags be added to the A to Z term list so the two schemes are linked in one place?
- Open: prefer committed PNG renders as in ADR 0007, or keep Mermaid text only for this folder?

Before sharing: confidentiality check, review assumptions, confirm classification label.
