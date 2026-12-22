# 13 Logical data model with PII register

Classification: Private – Draft · Version 0.1 · Applies to: Stages 0 to 5, Extensions E1, E4 (E7 and E8 stores described in text) · Audience: Technical Architect, Security, SRE, Product

`[ARCH]` A **logical** entity relationship diagram built from [docs/api-reference.md](../../api-reference.md), `contracts/` and the ADRs, **not** from migrations. Only attributes that a document shows are listed; any other column is `TBD`. Personal data fields carry the comment `PII` in the diagram and are listed in the register below, which is a proposal for review. Classes C0 to C3 are defined in [05](../non-diagrams/05-data-classification-and-retention.md). Requirement IDs: [00](../non-diagrams/00-specification-frozen.md).

> **Why this matters:** you cannot protect, retain or delete what you have not listed. The register shows which fields are personal, where they could be copied (audit logs, conversations, traces), and which tables have no retention rule yet.

## 13.1 Logical ERD

`[APP]` **Purpose:** entities and relationships of the relational data plus the vector chunk record. **Audience:** Technical Architect, Security. **Serves:** FR-1, FR-3, FR-5, FR-8, FR-10, FR-11, FR-17.

```mermaid
erDiagram
  COMPANY ||--o{ CONTACT : has
  COMPANY ||--o{ DEAL : has
  COMPANY ||--o{ INTERACTION : has
  COMPANY ||--o{ TASK : "follow-up for"
  COMPANY |o--o{ TOOL_AUDIT_LOG : "is subject of"
  COMPANY |o--o{ DOCUMENT : "optionally scopes"
  DOCUMENT ||--o{ DOCUMENT_CHUNK : "is cut into"
  CONVERSATION ||--o{ CONVERSATION_MESSAGE : holds

  COMPANY {
    int id PK
    string name
    string industry
    string website
    string relationship_status
  }
  CONTACT {
    int id PK
    string full_name "PII"
    string job_title "PII"
    string email "PII"
  }
  DEAL {
    int id PK
    string name
    decimal amount
    string status
    date expected_close_date
  }
  INTERACTION {
    int id PK
    string interaction_type
    string subject "PII possible"
    datetime occurred_at
    string summary "PII possible"
  }
  TASK {
    int id PK
    int company_id FK
    string note "PII possible"
    string status
    datetime created_at
  }
  TOOL_AUDIT_LOG {
    int id PK
    string tool_name
    json arguments "PII possible"
    string status
    string result_summary "PII possible"
    int company_id FK
    datetime created_at
  }
  DOCUMENT {
    int id PK
    string title
    string doc_type
    string source_path
    string company_name
  }
  DOCUMENT_CHUNK {
    string text "PII possible"
    vector dense
    vector bm25
    int company_id
    int page
    string sheet
    string knowledge_base
  }
  CONVERSATION {
    uuid id PK
    datetime created_at
    datetime last_used_at
  }
  CONVERSATION_MESSAGE {
    int id PK
    uuid conversation_id FK
    string role
    string content "PII possible"
    datetime created_at
  }
  INGESTION_RUN {
    int id PK
    datetime started_at
    datetime completed_at
    string status
    string embedding_model
    int documents_processed
    int chunks_created
    string error
  }
  SECURITY_AUDIT_LOG {
    int id PK
    string event_type
    string endpoint
    string pattern
    string location
    string excerpt "PII possible"
    datetime created_at
  }
```

**Legend.** Crow's-foot notation: `||` exactly one, `o{` zero or many, `|o` zero or one. `PK` primary key, `FK` foreign key, quoted comment marks personal data (`PII`) or free text that can hold it (`PII possible`). The ER diagram type has no colour classes in the Mermaid version this folder is checked with, so domain is given in the table below: APP for CRM and conversation data, AI for documents and chunks, SRE for audit and run records. Types are taken from the JSON examples in the API reference; database column names and types are `TBD`.

**Caption.** Figure 13.1: the company is the hub of the CRM data. Free-text fields (interaction summary, task note, tool arguments, message content, audit excerpt) are where personal data can appear even in tables that have no obvious personal columns.

| Entity | Domain | Store | Description | Source |
| --- | --- | --- | --- | --- |
| COMPANY | `[APP]` | Postgres | Account profile | api, companies |
| CONTACT | `[APP]` | Postgres | Person at a company | api, company detail |
| DEAL | `[APP]` | Postgres | Sales opportunity | api, company detail |
| INTERACTION | `[APP]` | Postgres | Email, call or note summary | api, company detail |
| TASK | `[APP]` | Postgres | Confirmed follow-up task | api, `/tasks` |
| TOOL_AUDIT_LOG | `[SRE]` | Postgres | One row per MCP tool call | api, `/tool-audit-log` |
| SECURITY_AUDIT_LOG | `[SRE]` | Postgres | One row per guardrail detection | api, `/security-audit-log` |
| DOCUMENT | `[AI]` | Postgres | Ingested file metadata and chunk count | api, `/documents` |
| DOCUMENT_CHUNK | `[AI]` | Qdrant (logical, not a table) | Text plus two vectors and payload fields (company, page, sheet, knowledge base) | ADR 0019, 0020, 0029 |
| INGESTION_RUN | `[SRE]` | Postgres | One row per ingest | api, `/ingestion-runs` |
| CONVERSATION | `[APP]` | Postgres | Server-side chat history header (E4) | ADR 0036 decision 12 |
| CONVERSATION_MESSAGE | `[APP]` | Postgres | One message, deleted with its conversation | ADR 0036 decision 12 |

**Relationships and their evidence.** `COMPANY` to `CONTACT`, `DEAL`, `INTERACTION`: the company detail response nests all three (api). `COMPANY` to `TASK` and `TOOL_AUDIT_LOG`: both carry `company_id` (api). `DOCUMENT` to `COMPANY`: the document list shows an optional `companyName`; whether it is a foreign key or a name match is `TBD`. `DOCUMENT` to `DOCUMENT_CHUNK`: a chunk belongs to a file (ADR 0020). `CONVERSATION` to message: cascade delete (ADR 0036 decision 12). `INGESTION_RUN` has no documented link to documents (`TBD`). The foreign-key columns of contact, deal and interaction are `TBD` (inferred from nesting, not shown).

## 13.2 Stores that are not in the ERD

| Store | Content | Why not drawn | Source |
| --- | --- | --- | --- |
| Agent checkpoint tables (Postgres) | Saved state of a paused agent run, per thread id | Created by the library; columns not documented here (`TBD`) | ADR 0018 decision 6 |
| Knowledge-base collections (Qdrant) | One collection per knowledge base, same chunk shape as DOCUMENT_CHUNK | Same shape; separate collections by design | ADR 0029 |
| Image-caption collection (Qdrant) | Captions of pictures, search like chunks | Optional (E8) | ADR 0050 |
| Knowledge graph (Neo4j) | Nodes Company, Person, Product, Issue, Contract, Document; eight allowed relations; each chunk is a `Document` node that mentions the others | Graph model; optional (E7) | ADR 0049 |
| Traces (Langfuse stores) | Spans with counts and names; text only when content capture is on | Operational data, optional | ADR 0022 |

Note: the Neo4j `Person` node means graph extraction can create personal-data nodes from document text (class C2 if real).

## 13.3 PII register (proposal for review)

Classes follow [05](../non-diagrams/05-data-classification-and-retention.md). "Basis" is where the field is shown. Status is **Proposal** for every row.

| # | Entity.field | Category | Class (if real) | Basis | Proposed handling | Status |
| --- | --- | --- | --- | --- | --- | --- |
| P1 | CONTACT.full_name | Direct identifier | C2 | api | Do not send to third parties unless needed; delete on request | Proposal |
| P2 | CONTACT.email | Direct identifier | C2 | api | Same; never in logs or traces | Proposal |
| P3 | CONTACT.job_title | Quasi-identifier | C2 | api | Same | Proposal |
| P4 | INTERACTION.summary, subject | Free text about people | C2 | api | Treat as personal; included in prompts and chunks | Proposal |
| P5 | TASK.note | Free text, user or model written | C2 | api | Limit to 200 characters (agent drafter); review before send | Proposal |
| P6 | TOOL_AUDIT_LOG.arguments, result_summary | Copies of tool inputs and outputs | C2 | api | Keep as record, set a retention period | Proposal |
| P7 | SECURITY_AUDIT_LOG.excerpt | Copy of user or document text | C2 | api; ADR 0024 | Retention setting exists (ADR 0022); PII guard records entity type and count, never the value | Proposal |
| P8 | CONVERSATION_MESSAGE.content | User free text | C2 | ADR 0036 | 24 h limit, delete route; guard-neutralised text stored | Proposal |
| P9 | DOCUMENT_CHUNK.text and source files | Document text | C1 or C2 | ADR 0020 | Classify per source folder; synthetic today | Proposal |
| P10 | Neo4j Person nodes | Extracted names | C2 | ADR 0049 | Delete with the graph when a person is removed | Proposal |
| P11 | Traces with content capture on | Copies of questions and answers | C2 | ADR 0022 | Keep capture off outside local use | Proposal |
| P12 | Agent checkpoint state | Drafted note, evidence | C2 | ADR 0018 | Add clean-up (deferred in ADR 0018) | Proposal |

**Fields that are not personal data** and are listed so nobody has to ask: company name, industry, website, deal name and amount, document title and path, ingestion counts, model names, patterns and event types.

## Assumptions and open questions

- Assumption: attribute names are the API's field names in snake case; the database may differ.
- Assumption: the register covers fields shown in the API reference and ADRs; fields that exist only in migrations are missing and listed as `TBD`.
- Open: the real foreign-key columns and types (needs the schema, which this plan did not read).
- Open: is `DOCUMENT.company_name` a foreign key or a name match?
- Open: who approves the register and the classes, and for which jurisdiction?

Before sharing: confidentiality check, review assumptions, confirm classification label.
