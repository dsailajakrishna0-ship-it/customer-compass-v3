# RAG variants: what each one fixes, and which ones this project builds

> **Level:** beginner friendly; read [Stage 4](../stages/04-retrieval-upgrade.md) first if "🟪retrieval" is new. **Reading time:** about 30 minutes.
> **Status:** written 2026-12-07. Every "Used here?" line was checked against the Python repo at `main` (after PR #124) and the Java repo at `origin/main` (after PR #96) on that date. Where a claim could not be checked it says so.
> **Decisions:** [ADR 0019](../adr/0019-hybrid-search-and-reranker.md), [0025](../adr/0025-agentic-retrieval.md), [0029](../adr/0029-knowledge-bases.md), [0030](../adr/0030-multi-source-strategies-as-a-graph.md), [0036](../adr/0036-conversation-memory.md), [0049](../adr/0049-graph-rag-on-neo4j.md), [0050](../adr/0050-multimodal-rag-with-captions.md)

**AI colour code:** 🟪 concept · 🟦 framework or tool · 🟩 data store or service · 🟧 model. Unmarked technical terms are ordinary software. [A to Z list](../ai-terms.md)

## In one minute

**🟪RAG** (retrieval-augmented generation) means: find the most useful pieces of your own data, put them in the 🟪prompt, and let the model answer from them with sources. The plain version has one weak spot at each step, and each "variant" is a fix for one of them:

| Step | What can go wrong | Variants that fix it |
| --- | --- | --- |
| **Cutting** the documents | A 🟪chunk loses the context around it | 🟪parent-document, 🟪contextual retrieval |
| **Understanding the question** | The question does not look like the text that answers it | 🟪query rewriting, 🟪HyDE, 🟪multi-query |
| **Finding** | Meaning search misses exact words; the right chunk is found but ranked low | 🟪hybrid search, 🟪reranking |
| **Knowing where to look** | The answer is in another corpus, or in a chain of facts across documents | multi-knowledge-base, 🟪agentic RAG, 🟪Graph RAG |
| **Checking** | The search returns weak evidence and the model answers anyway | 🟪corrective RAG, 🟪Self-RAG |
| **What the data is** | The data is a picture, a table of numbers, or a running conversation | 🟪multimodal RAG, 🟪text-to-SQL, memory |
| **Whether to 🟪retrieve at all** | The whole corpus might fit in one prompt | 🟪long context |

All the examples use this repo's **fictional** CRM data (`sample-data/`): Maya Chen at Acme Fabrication, Dr. Sarah Kim at Riverside Health Group, Tom Reyes at Vertex Analytics, Jordan Brooks at Northstar Logistics.

**Honesty rules for this note.** Costs and delays are described in words only (more calls, more delay), never in numbers, except where an ADR measured them and is linked. "Not built" means no code for it exists in the repo, not that it was tried and dropped.

## The comparison table

| Variant | Fixes | Extra model calls per question | Extra infrastructure | Built here (Python) | Built here (Java) |
| --- | --- | --- | --- | --- | --- |
| Naive 🟪RAG | nothing (the baseline) | 0 | 🟪vector database | **Yes** (default) | **Yes** (default) |
| 🟪Hybrid search | exact words missed by meaning search | 0 | a second (keyword) vector | **Yes**, optional | **Yes**, optional |
| 🟪Reranking | right 🟪chunk found but ranked low | 0 (a reranker call, not a 🟪chat model) | hosted reranker API | **Yes**, optional | **Yes**, optional |
| 🟪Agentic RAG | not knowing where to look | several (the model loops) | none | **Yes** | **Yes** |
| 🟪Corrective RAG | answering from weak evidence | 2 or more | none | **Yes**, optional | Not found |
| 🟪Self-RAG | unsupported claims in the answer | 1 or more | none | **Partly** (🟪grounding check only) | Not found |
| 🟪Query rewriting | question unlike the text | 1 | none | **Only inside 🟪corrective RAG** | Not found |
| 🟪HyDE | question unlike the text | 1 | none | No | No |
| 🟪Multi-query and fusion | one phrasing is not enough | 1, plus extra searches | none | No | No |
| 🟪Parent-document and small-to-big | chunk too small to read alone | 0 | a store for the parents | No | No |
| 🟪Contextual retrieval | chunk loses its context | 1 per chunk, at ingest | none | No | No |
| 🟪Graph RAG | answer is a chain of facts | 1 per chunk, at ingest | graph database | **Yes** (entity neighbourhood), optional | **Yes**, optional |
| 🟪Multimodal RAG | data is pictures | 1 per picture at ingest, 1 per question | none | **Yes** (🟪captions), optional | **Yes**, optional |
| Conversation memory | follow-up questions | 0 | conversation tables | **Yes** | Lab only |
| Multi-knowledge-base RAG | several corpora | 0 or 1 | one collection per corpus | **Yes** | **Yes** |
| 🟪Text-to-SQL | counts and totals | 1 | read-only database access | No (tools instead) | No (tools instead) |
| RAG vs 🟪long context | 🟪retrieval misses | 0 | none | No (not compared) | No (not compared) |

## How the variants we built fit together

Every built variant is an **optional layer** that starts from the same search. Nothing here replaces the baseline; it is always the first step.

```text
documents --chunk (600 characters, 100 overlap)--> embed --> Qdrant   (dense; plus keyword vectors if RETRIEVAL_MODE=hybrid)

question --> search (dense or hybrid) --> reranker (if on) --> chunks
                                                              |
         +----------------+----------------+----------------+
         |                |                |                |
   POST /chat/rag   POST /chat/graph   POST /chat/images   POST /chat/multi
   (+ corrective    (+ relations from  (+ look again at    (which knowledge
    layer if on)     Neo4j)             the best pictures)  base to search)

on every chat route: an optional conversationId gives the server-kept history
```

- `/chat/graph` and `/chat/images` call the same `retrieve_relevant_chunks` as the plain route, so 🟪hybrid search and the 🟪reranker apply to them too. 🟪Graph RAG and 🟪multimodal RAG add to that search; they never replace it.
- The chat routes accept `conversationId` (ADR 0036), including `/chat/multi`, `/chat/graph` and `/chat/images`, which each start a conversation turn the same way (checked in `routes/*.py`).
- The graph layer and the picture layer are separate routes; no route uses both. Whether the corrective layer applies to `/chat/graph` and `/chat/images` was not checked.

---

## 1. Naive RAG (the baseline)

![Naive RAG: embed the question, find the nearest chunks, answer from them](../img/diagrams/rag-variant-naive.png)

- **Problem it solves:** a model does not know your documents. Pasting them all in does not scale.
- **How it works:** cut each document into 🟪chunks, turn each chunk into a vector (an 🟪embedding), store them. At question time embed the question, take the nearest chunks, put them in the 🟪prompt, and answer with numbered sources.
- **Example:** "What does the Premium Operations Plan include for onboarding?" finds the renewal call with Maya Chen: up to three implementation sessions a year at no extra cost.
- **Cost and delay:** one embedding call and one chat call per question. The cheapest variant.
- **When not to use it alone:** when exact tokens matter (ids, error codes), when the answer needs several documents, or when the first search is often wrong. The other 15 sections are fixes for those cases.
- **Used here?** **Yes.** `RETRIEVAL_MODE=dense` is the default ([ADR 0019](../adr/0019-hybrid-search-and-reranker.md), `app/rag/retrieve.py`). Chunks are 600 characters with 100 overlap (`app/rag/chunking.py`). **Java: yes**, dense is the default (`RETRIEVAL_MODE`, `application.yml`; [Java ADR 0006](https://github.com/dsailajakrishna0-ship-it/customer-compass-v3-java/blob/main/docs/adr/0006-retrieval-and-rag-chat.md)).

## 2. Hybrid search

![Hybrid search: a meaning search and a keyword search, merged by rank](../img/diagrams/rag-variant-hybrid.png)

- **Problem it solves:** meaning search blurs exact words: a deal name, an invoice id, an error code, an abbreviation.
- **How it works:** run two searches, one by meaning (dense vectors) and one by words (🟪BM25 keyword vectors), then merge the two ranked lists by position with **🟪reciprocal rank fusion**.
- **Example:** "Which customer hit a 429?" The words "429" and "500 requests/minute" in the Vertex Analytics rate-limit ticket are exactly what a keyword search matches.
- **Cost and delay:** a second search per question and a second vector per 🟪chunk. No extra model call.
- **When not to use it:** when your questions are all loose paraphrases and exact terms never matter; then it adds storage and nothing else.
- **Used here?** **Yes, optional.** `RETRIEVAL_MODE=hybrid` (default `dense`), keyword vectors built in our code, merge in Python ([ADR 0019](../adr/0019-hybrid-search-and-reranker.md), `app/rag/sparse.py`). **Java: yes**, optional, a second 🟩Qdrant collection of BM25 vectors ([Java ADR 0016](https://github.com/dsailajakrishna0-ship-it/customer-compass-v3-java/blob/main/docs/adr/0016-hybrid-search-keyword-collection.md)).

## 3. Reranking

![Reranking: search many candidates, a second model re-orders them](../img/diagrams/rag-variant-rerank.png)

- **Problem it solves:** the search finds the right 🟪chunk but not at the top, and the 🟪prompt only has room for a few.
- **How it works:** fetch many candidates cheaply, then a **🟪reranker** reads the question together with each candidate and scores them more carefully. Keep the best few.
- **Example:** for "Who is waiting on a pricing breakdown?", two Acme documents both mention it; the reranker decides which should come first.
- **Cost and delay:** one extra API call per question and a little delay. It is a ranking model, not a 🟪chat model.
- **When not to use it:** when the plain search already puts the answer first, or when you cannot send chunk text to a hosted API.
- **Used here?** **Yes, optional.** `RERANK_PROVIDER=off|voyage|cohere`, default `off` ([ADR 0019](../adr/0019-hybrid-search-and-reranker.md), `app/rag/rerank.py`). **Java: yes**, optional ([Java ADR 0015](https://github.com/dsailajakrishna0-ship-it/customer-compass-v3-java/blob/main/docs/adr/0015-optional-reranker.md)).

## 4. Agentic RAG

![Agentic RAG: the model chooses which tool to call and when to stop](../img/diagrams/rag-variant-agentic.png)

- **Problem it solves:** a fixed pipeline always searches the same way. Some questions need several searches, in different places, with different words.
- **How it works:** give the model a search **tool** and let it decide what to search, how often, and when it has enough. Code keeps the step and time limits.
- **Example:** "How do I run the application, and what does Acme's plan include?" The model searches the `docs` 🟪knowledge base, then the CRM documents, then answers with sources from both.
- **Cost and delay:** several model calls per question, and the number varies. The hardest variant to predict.
- **When not to use it:** when one search is enough, or when you need a fixed, cheap, repeatable cost.
- **Used here?** **Yes.** `POST /chat/multi` with `"strategy": "agent"` gives the model a `search_knowledge_base` tool ([ADR 0030](../adr/0030-multi-source-strategies-as-a-graph.md), `app/agent/agents/knowledge_agent.py`); the supervisor team of E3 is a larger version ([E3 guide](../stages/E3-supervisor.md)). **Java: yes**, the same three strategies ([Java ADR 0018](https://github.com/dsailajakrishna0-ship-it/customer-compass-v3-java/blob/main/docs/adr/0018-multi-source-routing-strategies.md)).

## 5. Corrective RAG and Self-RAG

![Corrective RAG: check the passages, rewrite the query once if they are weak, check the answer's grounding](../img/diagrams/rag-variant-corrective.png)

- **Problem it solves:** the search returns the nearest 🟪chunks even when none of them helps, and the model answers anyway.
- **How it works (corrective):** a model grades the passages. If none help, it rewrites the query and searches once more. After the answer, a **🟪grounding check** lists claims that no source supports. **🟪Self-RAG** goes further: the model is trained to emit its own critique while it generates, and to decide on the fly whether to 🟪retrieve.
- **Example:** "What is Maya's export problem?" returns a renewal call first; the check keeps the support ticket about the 90-day export timeout and drops the rest.
- **Cost and delay:** two to three model calls per question instead of one, and a visible delay. [ADR 0025](../adr/0025-agentic-retrieval.md) holds the measured table and records that it is **not recommended as a default**.
- **When not to use it:** when the plain search is already good (as it was on our question set), or when latency matters.
- **Used here?** **Corrective: yes, optional.** `AGENTIC_RETRIEVAL=off|on`, default `off` (`app/rag/agentic.py`, [ADR 0025](../adr/0025-agentic-retrieval.md)). **🟪Self-RAG: partly.** We have the grounding check, which reports unsupported claims. We do **not** have the trained model or the on-the-fly retrieve decision. **Java: not found** (searched docs and code for corrective, 🟪agentic retrieval and grounding check; only the guard and reviewer 🟪agent matched, which are different things).

## 6. Query rewriting and HyDE

![Query rewriting and HyDE: change what gets embedded before searching](../img/diagrams/rag-variant-rewrite-hyde.png)

- **Problem it solves:** a question does not look like the text that answers it, so the nearest 🟪chunks are wrong.
- **How it works:** **🟪query rewriting**: a model rephrases the question (names, terms, no filler). **🟪HyDE** (hypothetical document 🟪embeddings): the model writes a *made-up answer*, and that text is embedded and searched, because an answer looks more like the stored chunks than a question does.
- **Example (🟪HyDE):** "Can alerts differ per customer?" becomes a made-up sentence like "Alert thresholds are configurable per customer", which sits close to the Northstar Logistics alerting ticket.
- **Cost and delay:** one extra model call before the search. HyDE can also invent wrong details that pull the search the wrong way.
- **When not to use it:** when questions already use the documents' own words.
- **Used here?** **🟪Query rewriting: only inside 🟪corrective RAG**, one retry (`app/rag/agentic.py`); the supervisor also writes its own search words ([E3.2](../python-extensions.md)). **🟪HyDE: not built.** **Java: not found** for either.

## 7. Multi-query and fusion

![Multi-query: several versions of the question, merged by rank](../img/diagrams/rag-variant-multi-query.png)

- **Problem it solves:** one phrasing finds only some of the relevant 🟪chunks.
- **How it works:** a model writes a few versions of the question, each is searched, and the lists are merged by 🟪reciprocal rank fusion.
- **Example:** "What do we need for Riverside's second clinic?" becomes "site-license add-on", "new location provisioning", and "scheduling data sync"; each finds a different part of the Riverside renewal call.
- **Cost and delay:** one model call plus several searches per question.
- **When not to use it:** when one search already finds everything, or latency is tight.
- **Used here?** **Not built.** The merge step exists (`rrf_fuse`), but it merges *hybrid* lists and, in the `all` strategy, lists from *different 🟪knowledge bases*, not rewrites of one question. **Java: not built.**

## 8. Parent-document and small-to-big retrieval

![Parent-document retrieval: search small pieces, hand the model the larger section around them](../img/diagrams/rag-variant-parent-document.png)

- **Problem it solves:** small 🟪chunks match well but are too short to read alone; big chunks are readable but match poorly.
- **How it works:** index small chunks, remember which larger section each came from, and when a small chunk matches, give the model its parent.
- **Example:** a small chunk "Status: Workaround shared. Follow-up scheduled." matches; the parent is the whole Acme export-timeout ticket, so the model also sees the 90-day limit and the workaround.
- **Cost and delay:** no extra model call; more text in the 🟪prompt and a place to store the parents.
- **When not to use it:** when documents are already short (many of our sample documents are one or two paragraphs).
- **Used here?** **Not built.** Chunks are fixed 600-character windows with 100 overlap; each keeps its character range and document (`app/rag/chunking.py`), but nothing returns a parent. [ADR 0027](../adr/0027-retrieval-manual-or-langchain.md) names a 🟦LangChain 🟪parent-document retriever as a reason to look again. **Java: not built.**

## 9. Contextual retrieval

![Contextual retrieval: a model adds a line of context to each chunk before it is embedded](../img/diagrams/rag-variant-contextual.png)

- **Problem it solves:** a 🟪chunk cut from the middle of a document no longer says who or what it is about.
- **How it works:** at ingest, a model reads the whole document and writes one line of context for each chunk ("From the Acme Fabrication support ticket of 2026-09-02"). That line plus the chunk is embedded (and keyword-indexed).
- **Example:** the chunk "She accepted the workaround for now" says nothing about which customer; with the context line it matches questions about Acme.
- **Cost and delay:** one model call per chunk at ingest, once; nothing extra at question time.
- **When not to use it:** when chunks already name their subject, or when ingest cost matters more than recall.
- **Used here?** **Not built.** Only the chunk's own text is embedded (`app/rag/ingest.py` embeds `chunk.content`); title and company are stored beside it. **Java: not built.**

## 10. Graph RAG

![Graph RAG: Qdrant finds the chunks, a fixed query reads the relations around them in Neo4j](../img/diagrams/rag-variant-graph.png)

- **Problem it solves:** the answer is a chain of facts spread over several documents, which no single 🟪chunk contains.
- **How it works:** a model reads each chunk once and writes down things and relations (Maya Chen RAISED the export issue; the issue AFFECTS the dashboard). Those go into a graph. At question time, take the best chunks, find the things in them, and add the relations around them to the sources.
- **Two kinds, and which we built.** (1) **Entity-neighbourhood expansion**: look up the relations next to the things in the best chunks. **This is what we built.** The query is fixed, read-only and parameterised (1 or 2 hops), not written by a model. (2) The **🟪community-summary** kind (the Microsoft-style one): find clusters of related things in the graph, have a model write a summary of each cluster in advance, and answer broad "what are the main themes" questions from those summaries. **We did not build that.**
- **Cost and delay:** one model call per chunk at ingest (the large cost); a graph query at question time. Entities written two ways ("Maya", "Maya Chen") become two nodes, because there is no entity resolution ([ADR 0049](../adr/0049-graph-rag-on-neo4j.md)).
- **When not to use it:** when questions are answered by one document. Quality on our data is **not measured** ([ADR 0049](../adr/0049-graph-rag-on-neo4j.md) says so).
- **Used here?** **Yes, optional.** `GRAPH_RAG=on` and `POST /chat/graph`, 🟩Neo4j in a compose profile, 🟦LangChain's `LLMGraphTransformer` for extraction ([ADR 0049](../adr/0049-graph-rag-on-neo4j.md), [E7 guide](../stages/E7-graph-rag.md)). **Java: yes**, optional ([Java ADR 0057](https://github.com/dsailajakrishna0-ship-it/customer-compass-v3-java/blob/main/docs/adr/0057-graph-rag-java.md)).

## 11. Multimodal RAG

![Multimodal RAG: a vision model writes a caption per picture, the captions are searched, the best pictures are looked at again](../img/diagrams/rag-variant-multimodal.png)

- **Problem it solves:** a chart, an account map, a screenshot or a scanned invoice holds facts a text index cannot see.
- **How it works:** two ways. **🟪Caption then embed:** a 🟪vision model describes each picture once, and the description is 🟪chunked, embedded and searched like text. **Direct image 🟪embeddings:** a multimodal embedding model puts pictures and text in one vector space, so a question can match a picture without a caption.
- **Which we chose:** **🟪caption then embed**, plus a second look: at question time a vision model looks at the best one or two pictures with the question. We did not use direct image embeddings, because we had not verified a free multimodal embedding model for our keys ([ADR 0050](../adr/0050-multimodal-rag-with-captions.md)).
- **Example:** "Which quarter had the most Acme renewals?" is answered from the bar chart `acme-renewals-by-quarter.png` in `sample-data/images/`.
- **Cost and delay:** one vision-model call per picture at ingest; at question time one vision call for the look step.
- **When not to use it:** when the pictures hold no facts you need, or when captions lose what matters (exact numbers in a dense chart). Caption quality is **not measured** here.
- **Used here?** **Yes, optional.** `MULTIMODAL_RAG=on` and `POST /chat/images` ([ADR 0050](../adr/0050-multimodal-rag-with-captions.md), [E8 guide](../stages/E8-multimodal-rag.md)). **Java: yes**, optional ([Java ADR 0058](https://github.com/dsailajakrishna0-ship-it/customer-compass-v3-java/blob/main/docs/adr/0058-multimodal-rag-java.md)).

## 12. Conversational (memory) RAG

![Conversational RAG: the server keeps the messages and sends a window of them with each question](../img/diagrams/rag-variant-memory.png)

- **Problem it solves:** "and what about the second clinic?" only makes sense with the earlier messages.
- **How it works:** the server stores each conversation; with a `conversationId` it loads a window of recent messages and sends them with the new question.
- **Example:** after asking about Riverside's renewal, "when must the new location be provisioned?" is answered from the earlier turn (two weeks before go-live).
- **Cost and delay:** no extra model call; more tokens in the 🟪prompt as the window grows, so the window is capped.
- **When not to use it:** for one-shot questions; conversations are limited to 24 hours here.
- **Used here?** **Yes.** An optional `conversationId` on the chat routes, window of 20 messages and 16,000 characters ([ADR 0036](../adr/0036-conversation-memory.md), [E4 guide](../stages/E4-conversation-memory.md)); the comparison lab also builds it with 🟦LangChain and 🟦LangGraph ([ADR 0042](../adr/0042-comparison-lab-conversation-memory.md)). **Java: lab only.** It is a comparison backend ([Java ADRs 0050 to 0052](https://github.com/dsailajakrishna0-ship-it/customer-compass-v3-java/blob/main/docs/adr/0050-conversation-memory-comparison.md)); the main Java API has no `conversationId` (searched `apps/api-java/src/main`, none found).

## 13. Multi-knowledge-base RAG

![Multi-knowledge-base RAG: three ways to choose where to search](../img/diagrams/rag-variant-multi-kb.png)

- **Problem it solves:** your data is in several corpora (the CRM documents, the project docs, an agri-supply handbook) and one index would mix them.
- **How it works:** each corpus has its own collection. Choose where to search by a **router** (a small model picks), by **all** (search each, merge by rank), or by an **🟪agent** (the model calls a search tool).
- **Example:** "How do I run the application?" is routed to the `docs` 🟪knowledge base, not to the CRM documents.
- **Cost and delay:** `route` adds one small call; `all` adds searches; `agent` adds several calls.
- **When not to use it:** with one corpus. A wrong routing choice hides a corpus ([ADR 0030](../adr/0030-multi-source-strategies-as-a-graph.md)).
- **Used here?** **Yes.** `POST /chat/multi`, strategies `route`, `all`, `agent` ([ADR 0029](../adr/0029-knowledge-bases.md), [0030](../adr/0030-multi-source-strategies-as-a-graph.md), [0032](../adr/0032-multi-source-strategy-results.md)). **Java: yes** ([Java ADRs 0017 to 0019](https://github.com/dsailajakrishna0-ship-it/customer-compass-v3-java/blob/main/docs/adr/0017-knowledge-bases.md)).

## 14. Text-to-SQL and structured RAG

![Structured data: the model calls a tool with typed arguments instead of searching text](../img/diagrams/rag-variant-text-to-sql.png)

- **Problem it solves:** questions about counts, sums and lists ("how many open deals?") are not found by text similarity; they are queries.
- **How it works:** **🟪text-to-SQL** has a model *write* the query and runs it. The safer sibling, which we use, gives the model a **tool** with typed arguments that runs a fixed query.
- **Example:** "How many open deals does Acme Fabrication have?" calls `get_open_deals(company_name="Acme Fabrication")`.
- **Cost and delay:** one model call to choose the tool, one to word the result.
- **When not to use 🟪text-to-SQL:** with untrusted input and write access; a model-written query can be steered. Keep it read-only and parameterised, or use tools.
- **Used here?** **Not 🟪text-to-SQL.** Our CRM data is reached by tools (`get_company_summary`, `get_open_deals`, `search_documents` and others in `contracts/mcp-tools.json`), not by model-written SQL, and not as 🟪RAG. **Java:** the same tool contract.

## 15. RAG vs long context

![Long context: put everything in one prompt instead of retrieving](../img/diagrams/rag-variant-long-context.png)

- **Problem it solves:** 🟪retrieval can miss, and building it is work. If the corpus fits in one 🟪prompt, skip retrieval.
- **How it works:** send every document and the question in one prompt to a model with a large context window.
- **Example:** our sample documents are short, so in principle all of them could fit in one prompt. We did not test it.
- **Cost and delay:** cost and delay grow with the size of the prompt on every question, and models can overlook facts in the middle of very long input.
- **When not to use it:** for large or changing corpora, for sources you must cite exactly, or when cost per question matters.
- **Used here?** **Not built and not compared.** No test of this alternative exists in the repo. **Java: same.**

---

## Which one, when

| Your situation | Try first | Then |
| --- | --- | --- |
| Starting out | **Naive 🟪RAG** with a similarity floor and citations | measure before adding anything |
| Exact words (ids, codes, names) get missed | **🟪Hybrid search** | **🟪Reranking** |
| Right 🟪chunk found but ranked low | **🟪Reranking** | tune how many candidates |
| Chunks are too small to understand | **🟪Parent-document** or **🟪contextual retrieval** | not built here |
| Questions are phrased unlike the documents | **🟪Query rewriting**, **🟪HyDE**, **🟪multi-query** | not built here (except rewrite inside corrective) |
| Several corpora | **Multi-knowledge-base** (`route`, `all`, `agent`) | **🟪Agentic RAG** for hard questions |
| The answer is a chain of facts across documents | **🟪Graph RAG** | measure it on questions that need two documents |
| The data is pictures | **🟪Multimodal RAG** (🟪captions first) | direct image 🟪embeddings, if a model is available |
| Counts, totals and lists | **Tools** or 🟪text-to-SQL | keep it read-only |
| Follow-up questions | **Memory** | cap the window |
| Weak evidence leads to wrong answers | **🟪Corrective RAG**, a 🟪grounding check | measure; ours was not worth the delay as a default |
| Small, stable corpus | **Long context** | not built here |

## What is still unknown

- Whether 🟪Graph RAG or 🟪multimodal RAG improve answers on this project's data: no live model run has been done for either ([ADR 0049](../adr/0049-graph-rag-on-neo4j.md), [0050](../adr/0050-multimodal-rag-with-captions.md)).
- How the variants not built (🟪HyDE, 🟪multi-query, 🟪parent-document, 🟪contextual retrieval, 🟪long context) would score on our question set. This note makes **no claim** about them beyond what they do in general.

## Glossary

The new terms in this note are in the [A to Z list](../ai-terms.md): 🟪HyDE, 🟪multi-query 🟪retrieval, 🟪parent-document retrieval, 🟪contextual retrieval, 🟪Self-RAG, 🟪text-to-SQL, 🟪long context and 🟪community summaries, next to the ones that already existed (🟪hybrid search, 🟪reranker, 🟪corrective RAG, 🟪Graph RAG, 🟪multimodal RAG, 🟪query rewrite, 🟪RRF).
