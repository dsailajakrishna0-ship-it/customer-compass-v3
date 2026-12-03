# Code walkthrough: how LangGraph and LangChain are used in the Python app

> **Level:** intermediate; read the [Stage 3 guide](stages/03-langgraph-port.md) first for the plain-language story.
> **Reading time:** about 40 minutes. **Code read at:** commit `63c69bc` (`apps/api-py/app/`). Line numbers are from that commit and drift; search for the function name if a line is off.
> **Decisions:** [ADR 0018](adr/0018-langgraph-graph-and-resume.md), [0026](adr/0026-chunker-manual-or-langchain.md), [0027](adr/0027-retrieval-manual-or-langchain.md), [0028](adr/0028-agent-manual-or-prebuilt.md), [0030](adr/0030-multi-source-strategies-as-a-graph.md), [0033](adr/0033-supervisor-with-specialist-agents.md), [0046](adr/0046-tools-generated-from-openapi.md), [0047](adr/0047-mcp-resources-prompts-and-adapters.md)


Framework API names such as `StateGraph` are written in code font and are not coloured. The plain-words name next to each one is the coloured term.

---

**AI colour code:** 🟪 concept · 🟦 framework or tool · 🟩 data store or service · 🟧 model. Unmarked technical terms are ordinary software. [A to Z list](ai-terms.md)

## 1. Summary first: what the use case does

**Who uses it.** An account manager at a small business who works from a CRM (customer records, past interactions, tasks) and a pile of documents (contracts, notes, policies). All data in this project is fictional.

**What they do.** They type a request such as "Prepare a follow-up for Acme Corp: they went quiet after the renewal quote." They do not pick tools or steps. The **account follow-up 🟪agent** does these steps in order:

1. **Guard the request** and find which customer it is about.
2. **Collect evidence** from the CRM (facts and interactions) and from the documents (a search).
3. **Analyse**: a model proposes one next action, citing the evidence it used (E1, E2 and so on).
4. **Review**: a second model plus two plain code rules check the proposal. If it fails, it goes back for **one** revision.
5. **Draft** a short follow-up note, and scan it before showing it.
6. **Pause for a human.** Nothing has been written yet. The user sees the evidence, the recommendation, the review, the step-by-step trace and the proposed note, and clicks confirm or decline.
7. **Write** the task, only after confirm.

Two more features use the same two frameworks and are covered in the walkthrough, one line each here:

- **Multi-source chat graph.** One question is answered from the CRM and the documents using one of three strategies: `route` (a router picks the source), `all` (always search both), or `agent` (a tool loop with a limit).
- **Supervisor with specialists.** A supervisor picks which specialist runs next (CRM facts, researcher, analyst, reviewer, drafter, answerer). Which specialist is *allowed* to run is decided by code rules, not by the model. In task mode it stops at the same approval gate.

![Use-case flow. The account manager sends a request. Part 1 of the LangGraph graph runs classify, evidence and documents, analyze, review (with one revision loop back to analyze) and draft. Part 2 pauses at human_approval, saved in Postgres. The user sees the evidence, recommendation, review, trace and proposed note, then confirms; the write node creates the task, or a decline creates nothing.](img/diagrams/walkthrough-usecase.png)

<sub>Diagram source: [walkthrough-usecase.mmd](diagrams/walkthrough-usecase.mmd)</sub>

![Who does what. LangGraph is a core dependency: graphs, the Postgres checkpointer with a thread id, interrupt and resume, and the recursion limit. LangChain is optional and off by default: the text splitter, embeddings and Qdrant vector store, the chat model, tools and create_agent, and the MCP adapters client lab. Our plain code is the default and stays in charge of safety: the LLM gateway, guardrails and the confirm gate, ingestion and search and citations, the step and time budget, trace and audit log, evals and the MCP server.](img/diagrams/walkthrough-who-does-what.png)

<sub>Diagram source: [walkthrough-who-does-what.mmd](diagrams/walkthrough-who-does-what.mmd)</sub>

**The one-sentence design.** 🟦LangGraph runs the *order of steps* and the *pause*; our own code decides *what is safe*; 🟦LangChain is an optional second implementation we measured against ours and did not adopt as the default.

---

## 2. Terminology

Each row: the plain-words term (coloured), the exact API name where there is one, one line on what it is, and where it lives in our code.

### 2.1 LangGraph terms (a core dependency)

| Term | API name | What it is | Where in our code |
| --- | --- | --- | --- |
| **🟪State graph** | `StateGraph` | The object you add steps and arrows to, then compile into something runnable. | `agent/workflow.py:386` (`build_graph`), `routes/multi_chat.py:407`, `agent/supervisor.py:414` |
| **State** | `AgentState` (a `TypedDict`) | The shared record every step reads and updates. Plain data only. | `agent/workflow.py:63`, `MultiState` at `multi_chat.py:89`, `SupervisorState` at `supervisor.py:84` |
| **Node** | `add_node` | One step: an async function that takes the state and returns only the keys it changed. | `classify` 146, `evidence` 180, `analyze` 256, `review` 276, `draft` 318 |
| **Edge** | `add_edge` | A fixed arrow: after A, always B. | `workflow.py:398-402` |
| **🟪Conditional edge** | `add_conditional_edges` | An arrow chosen by a small function that reads the state and returns the next node name. | `after_classify` 176, `after_review` 305, `after_approval` 375 |
| **Start and end** | `START`, `END` | The graph's entry point and the stop marker. | `workflow.py:27`, edges at 398 and 407 |
| **Compile** | `compile(checkpointer=...)` | Freezes the graph into a runnable object. Passing a 🟪checkpointer turns on saving. | `workflow.py:386-408` (none) and `411-423` (with one) |
| **🟪Checkpointer** | `AsyncPostgresSaver` | Saves the state after every step so a run can stop and continue later, even after a restart. | `agent/checkpoint.py:21-37` |
| **🟪Thread id** | `thread_id` | The key a saved run is stored under. Same id, same run. | `checkpoint.py:47-53`, `workflow.py:508-510` |
| **Interrupt** | `interrupt()` | Stops the run at this node, saves it, and hands a payload to the caller. | `workflow.py:371` |
| **Resume** | `Command(resume=...)` | Continues a saved run; the value becomes what `interrupt()` returns. | `workflow.py:544` |
| **🟪Recursion limit** | `recursion_limit` | A hard cap on node steps per run, a backstop against loops. | `workflow.py:60` (30), `multi_chat.py:64` (40), `supervisor.py:59` |
| **Async invoke** | `ainvoke` | Runs the graph to its end (or to an interrupt). | `workflow.py:484-505`, `multi_chat.py:456-477` |
| **Run config** | `RunnableConfig` | A small dict passed to every node. We use it to carry our own per-run context (model, budget, trace). | `workflow.py:84-106` |
| **🟪Tool node** | `ToolNode` | 🟦LangGraph's ready-made step that runs 🟪tool calls. **We do not use it**; our tool loop is hand-written nodes. | `multi_chat.py:308` (`run_tools`) |

### 2.2 LangChain terms (the optional side, off by default)

| Term | API name | What it is | Where in our code |
| --- | --- | --- | --- |
| **Text splitter** | `RecursiveCharacterTextSplitter` | Cuts text into 🟪chunks, preferring paragraph and sentence breaks. | `frameworks/chunker.py:26-34` |
| **🟪Embeddings interface** | `Embeddings` | The shape 🟦LangChain expects from an embedding model. We wrap our own embedding function in an adapter. | `frameworks/retriever.py:42-66` (`OurEmbeddings`) |
| **🟪Vector store** | `QdrantVectorStore` | LangChain's wrapper over the 🟩Qdrant database for storing and searching vectors. | `frameworks/retriever.py:69-87`, search at 107-122 |
| **🟪Chat model** | `BaseChatModel` | The shape LangChain expects from a model. Ours is an adapter that forwards to our own gateway. | `frameworks/agent.py:99-137` (`GatewayChatModel`) |
| **Tool decorator** | `@tool` | Turns a function into a tool a model can call. | `frameworks/agent.py:153, 184, 207` |
| **🟪Bind tools** | `bind_tools` | Tells a chat model which tools it may call. | `frameworks/agent.py:114-116` |
| **Prebuilt 🟪agent** | `create_agent` | A ready-made loop: model picks a tool, tool runs, repeat until the model answers. | `frameworks/agent.py:244-248` |
| **Messages** | `HumanMessage` and friends | The typed objects a LangChain agent reads and writes. | `frameworks/agent.py:262-265` |
| **🟪MCP adapters** | `MultiServerMCPClient` | Connects to an 🟦MCP server and turns its tools, resources and 🟪prompt into LangChain objects. Client side only. | `comparisons/mcp-client/withLangGraph/mcp_tools_with_langgraph.py:28-48` |

### 2.3 AI terms you will meet in the code

| Term | What it is | Where in our code |
| --- | --- | --- |
| **🟪RAG** | Retrieval-augmented generation: find relevant text first, then let the model answer from it. | `rag/retrieve.py:236`, used by the `documents` node |
| **🟪Embeddings** | Lists of numbers that capture meaning, so similar text lands close together. | `rag/embeddings.py` |
| **🟪Retrieval** | Finding the most relevant stored chunks for a question. | `rag/retrieve.py:236` (`retrieve_relevant_chunks`) |
| **🟪Hybrid search** | Meaning-based and keyword-based search combined. | `rag/retrieve.py:184, 201` |
| **🟪RRF** | Reciprocal rank fusion: merges two ranked lists into one. | `rag/retrieve.py:163` (`rrf_fuse`) |
| **🟪Reranker** | A second, more careful model that re-orders the top hits. | `rag/rerank.py:72` |
| **🟪Tool calling** | The model asks for a function to be run, with arguments. | `routes/multi_chat.py:308`, `frameworks/agent.py:140-227` |
| **🟪Agent** | A model-driven loop that chooses actions. Ours choose from a fixed menu inside code limits. | `agent/agents.py`, `multi_chat.py:276` |
| **🟪Human approval** | A person confirms before anything is written. | `workflow.py:358`, `routes/agent.py:72` |
| **🟪Guardrails** | Checks on what goes into and out of a model. | `guardrails/prompt_guard.py:85, 188, 223` |
| **🟪Prompt injection** | Text that tries to give the model new orders. | `guard_input`, `scan_and_neutralize`, `wrap_untrusted_context` |
| **Citations** | Labels (E1, E2) that tie each claim to a piece of evidence. | `workflow.py:125-135`, `agents.py:123-126` |
| **🟪Structured output** | The model returns data in a fixed shape, not free text. | `agent/agents.py` (analyst and reviewer) |
| **🟪LLM gateway** | One internal function every model call passes through (fallback, retries, usage). | `llm/gateway.py:198` |
| **🟪Query routing** | Choosing which source answers a question. | `multi_chat.py:213` (`ask_router`) |
| **🟦MCP** | Model Context Protocol: a standard way to expose tools, resources and prompts. | `mcp/server.py`, `mcp/tools.py` |

---

## 3. Walkthrough, in execution order

### 3.1 The account follow-up agent (LangGraph)

**Entry.** `POST /agent/recommend` (`routes/agent.py:56-68`). First a plain-code check, `needs_agent` (`agent/policies.py:56-64`), sends simple questions to the ordinary chat. Only analysis requests run the graph. `make_llm` (`routes/agent.py:38-52`) builds the model callable. A missing key becomes a clear 503, not a stack trace.

**Why two graphs.** `build_graph()` (`workflow.py:386-408`) has **no 🟪checkpointer**: Part 1 runs once and is thrown away. `build_approval_graph(checkpointer)` (`workflow.py:411-423`) has one: Part 2 holds only the gate and the write. Part 2 is saved under a 🟪thread id derived from the company and the note, because the API contract has no run id ([ADR 0018](adr/0018-langgraph-graph-and-resume.md), amendment).

The shape of Part 1, as written:

```python
398    graph.add_edge(START, "classify")
399    graph.add_conditional_edges("classify", after_classify, ["evidence", END])
400    graph.add_edge("evidence", "documents")
401    graph.add_edge("documents", "analyze")
402    graph.add_edge("analyze", "review")
403    graph.add_conditional_edges(
404        "review", after_review, {"draft": "draft", "revise": "prepare_revision"}
405    )
406    graph.add_edge("prepare_revision", "analyze")
407    graph.add_edge("draft", END)
```

| Step | What it does | State out | Code |
| --- | --- | --- | --- |
| Start | `_run_account_review` builds a `RunContext` (model, limits, step budget, trace) and runs Part 1 with `ainvoke` under a time limit. The context travels in `config["configurable"]["ctx"]`, so it is never saved in state. | in: `message` | `workflow.py:484-505` |
| `classify` | Runs the input guard on the request, then finds the company. No company: `status = company_not_found`, stop. | `question_finding`, `company`, `company_names`, `status` | `workflow.py:146`, `after_classify` 176 |
| `evidence` | Reads CRM facts and interactions. Each item gets a label (E1, E2...) and its text is scanned for injected instructions. | `evidence`, `findings` | `workflow.py:180`, `_add_item` 125 |
| `documents` | 🟪Retrieves document 🟪chunks for the request and adds them as more evidence. This is our retrieval, not 🟦LangChain. | `evidence` (more items) | `workflow.py:230` |
| `analyze` | The Analyst 🟪agent proposes one action. It sees evidence only inside an "untrusted data" wrapper. It cannot call tools or choose the next step. | `recommendation` | `workflow.py:256`, `agents.py:133` |
| `review` | The Reviewer agent returns approve or revise. Two **code** rules run too: an unknown citation, or no citation at all, forces revise. | `review` | `workflow.py:276`, `agents.py:123-146` |
| `after_review` | Approved, or revisions used up (limit 1): go to `draft`. Otherwise `prepare_revision` copies the reasons into `feedback` and loops back to `analyze`. | `feedback`, `revisions` | `workflow.py:305, 314` |
| `draft` | The Task Drafter writes the note. Output scans check the action, rationale and note (injection, other customers' names). | `task_note`, `output_findings`, `flagged`, `status = completed` | `workflow.py:318`, `agents.py:158` |

Each node also spends from a step budget (`RunBudget.spend`, `policies.py:37-51`), which raises when the run passes 8 steps or 180 seconds (`AgentLimits`, `policies.py:19-34`). `Trace.record` (`trace.py:39`) writes each step to the trace the user sees and to a span.

**The pause.** When Part 1 completes, `_pause_at_gate` (`workflow.py:513-519`) runs the approval graph with the finished state under the derived thread id. It builds the config with `_thread_config`, adds the run context, and calls `_approval_graph(saver).ainvoke(final, config=config)`.

The `human_approval` node calls `interrupt(...)` (`workflow.py:358-372`):

```python
371    answer = interrupt({"proposedNote": note.neutralized_text})
372    return {"approved": bool(answer.get("confirm"))}
```

🟦LangGraph saves the state to Postgres through `AsyncPostgresSaver` (`checkpoint.py:21-37`: a pool of 1 to 3 connections, autocommit, `await saver.setup()` creates the tables) and returns control. Nothing has been written to the CRM. The HTTP response carries the evidence, recommendation, review, trace and proposed note.

**The 🟪thread id.** `checkpoint.py:47-53` hashes the company name and the note:

```python
key = f"{company_name.strip().casefold()}|{note.strip()}"
return "followup-" + hashlib.sha256(key.encode()).hexdigest()[:32]
```

The confirm request already carries both, so the API needs no new field. Edit the note and the id changes, so the saved run is not found (see the fallback below).

**The resume.** `POST /agent/confirm` (`routes/agent.py:72-89`) scans the note again, then calls `resume_run` (`workflow.py:522`, body at 533-545):

```python
541    snapshot = await graph.aget_state(config)
542    if snapshot.next != ("human_approval",):
543        return None
544    final = await graph.ainvoke(Command(resume={"confirm": confirm}), config=config)
```

`interrupt()` now returns `{"confirm": ...}`. `after_approval` (`workflow.py:375`) goes to `write` on true and to `END` on false. `write` (`workflow.py:379`) is the **only** node that changes anything. If no saved run is found (restart without the database, edited note) the route falls back to writing directly on confirm or declining.

**Where 🟪guardrails and the gate sit.** Guards are plain code called *inside* nodes: the input guard in `classify`, text scans in `evidence`, output scans in `draft`, and a second scan in the confirm route. They are not graph features. The confirm gate is a graph node, but the write also goes through a tool that takes `confirm=True` (`workflow.py:379-383`). Two layers, on purpose.

**Why this way.** LangGraph gives us the step order, the loop with a limit, the saved pause and the resume. It does *not* give us safety, and we did not hand safety to it. See [ADR 0018](adr/0018-langgraph-graph-and-resume.md).

### 3.2 The multi-source chat graph (LangGraph)

File: `routes/multi_chat.py`. One graph with three strategies ([ADR 0030](adr/0030-multi-source-strategies-as-a-graph.md)), compiled once with no checkpointer (it has no pause). Edges from `build_graph` (407-436), condensed:

```python
graph.add_edge(START, "guard")
graph.add_conditional_edges("guard", by_strategy, ["router", "plan_all", "agent_turn"])
graph.add_conditional_edges("router", after_router, ["search", "respond"])
graph.add_conditional_edges("agent_turn", after_agent_turn, ["run_tools", "finish"])
graph.add_conditional_edges("run_tools", after_tools, ["agent_turn", "force_final"])
```

| Strategy | Path | Notes |
| --- | --- | --- |
| `route` | `guard` → `router` → `search` or straight to `respond` → `END` | `ask_router` (213) asks a model which source; `after_router` (225) branches. |
| `all` | `guard` → `plan_all` → `search` → `respond` → `END` | Always searches both; no routing call. |
| `agent` | `guard` → `agent_turn` ⇄ `run_tools` → `finish` | A cycle. `after_tools` (369) sends it to `force_final` (374) when the step limit is hit, so the user still gets an answer. |

State is `MultiState` (89-112). `run` (456-477) calls `ainvoke` with the limit from line 64 (`RECURSION_LIMIT = 40`). The agent loop is hand-written: `agent_turn` (276) asks the model, `run_tools` (308) runs the requested tools, and there is **no `ToolNode`**. We kept the loop visible so the step limit and tracing stay in our code.

### 3.3 The supervisor and specialists (LangGraph)

File: `agent/supervisor.py` ([ADR 0033](adr/0033-supervisor-with-specialist-agents.md)). A supervisor node picks the next specialist; every specialist hands control back to it. From `build_graph` (414-435), condensed:

```python
graph.add_edge(START, "supervisor")
graph.add_conditional_edges(
    "supervisor", after_supervisor, {**{name: name for name in SPECIALISTS}, FINISH: END}
)
for name in SPECIALISTS:
    graph.add_edge(name, "supervisor")  # every specialist hands control back
```

The important part is `allowed()` (129-151): the model may *choose*, but only among the specialists whose preconditions code says are met. The analyst needs evidence, the reviewer needs a recommendation, the drafter needs a reviewed recommendation that was approved or is out of revisions, and `FINISH` needs the note. The `supervisor` node (232-272) works within that list. `MAX_RESEARCH` (53) caps extra research. `_run` (506-532) reuses `workflow._pause_at_gate` (523), so task mode stops at the **same** approval gate and resumes through the same route. Answer mode ends in an `answerer`, with no gate because nothing is written.

### 3.4 The LangChain side: three seams (optional)

LangChain is not in `pyproject.toml` or `uv.lock`. It installs from `evals/requirements-frameworks.txt`, and `require()` (`frameworks/__init__.py:23`) imports a package lazily. Three settings choose the implementation (`config.py:117-123`); each defaults to `manual`.

| Seam | Where it is read | LangChain implementation | What it replaces |
| --- | --- | --- | --- |
| `CHUNKER_IMPL` | `rag/chunking.py:31` | `frameworks/chunker.py`: `RecursiveCharacterTextSplitter(... add_start_index=True ...)` then `create_documents` (26-34) | our chunker |
| `RETRIEVAL_IMPL` | `rag/retrieve.py:282-287` | `frameworks/retriever.py`: `OurEmbeddings` adapter, `QdrantVectorStore`, `similarity_search_with_score` with `score_threshold` (107-122). Dense only: no keyword half, no fusion, no 🟪reranker. | `retrieve_relevant_chunks` |
| `AGENT_IMPL` | `agent/workflow.py:432` | `frameworks/agent.py`: `GatewayChatModel` over our gateway, three `@tool` functions, `create_agent` (244-248), `ainvoke` with `AGENT_RECURSION_LIMIT = 24` (262-265) | the **analyst** step, through `build_graph_frameworks` (282-300) |

The `create_agent` call, as written:

```python
244    agent = agent_module.create_agent(
245        model=gateway_chat_model(ctx),
246        tools=_tools(state, ctx, items, findings),
247        system_prompt=RESEARCH_SYSTEM_PROMPT,
248    )
```

Notes on the design:

- **The gateway stays in the middle.** `GatewayChatModel` forwards model calls to our gateway (`llm/gateway.py:198`), so fallback, retries and usage counting still apply.
- **Safety still wraps it.** The agent sees the request only as the input guard left it, with injection phrases redacted (the code comment near `agent.py:253` says so), and the same reviewer and output scans run afterwards. `rag/ingest.py:99-104` adds framework metadata when this seam is on.
- **What the measurements said.** Chunker: 33 chunks for ours and 34 for LangChain over 19 documents; ours cut a word on 6 of 33 chunks; LangChain's recall was better by 1 of 36 questions; we kept ours for parity with the Java edition ([ADR 0026](adr/0026-chunker-manual-or-langchain.md)). Retrieval: ours wins, and the LangChain version needed about 2.7 times the code ([ADR 0027](adr/0027-retrieval-manual-or-langchain.md)). Agent: valid citations on 14 of 14 for ours against 8 of 13 for the 🟪prebuilt agent ([ADR 0028](adr/0028-agent-manual-or-prebuilt.md)). Each decision kept `manual` as the default. These numbers are copied from the ADRs; this document did not re-run them.

### 3.5 The MCP adapters lab (E6)

`comparisons/mcp-client/withLangGraph/mcp_tools_with_langgraph.py` is a **client-side** lab ([ADR 0047](adr/0047-mcp-resources-prompts-and-adapters.md)). It connects with `MultiServerMCPClient` (line 28), loads tools with `get_tools` (33), resources with `get_resources` (38) and the 🟪prompt with `get_prompt` (43), and hands the tools to `create_agent` (48). The 🟦MCP **server** is our own FastMCP code in `mcp/server.py` and `mcp/tools.py`; the adapters never touch it. The tools come from our OpenAPI generation ([ADR 0046](adr/0046-tools-generated-from-openapi.md)). The lab runs in its own environment, so it adds nothing to the app's dependencies.

### 3.6 What is NOT LangGraph or LangChain

These stay ordinary code, on purpose:

- **The 🟪LLM gateway** (`llm/gateway.py`): fallback, retries and usage.
- **🟪Retrieval, 🟪hybrid search, the 🟪reranker and ingestion** (`rag/retrieve.py`, `rerank.py`, `ingest.py`, `parse.py`, `embeddings.py`), unless a seam above is turned on.
- **🟪Guardrails** (`guardrails/`): detection, neutralising and output scans.
- **The step and time budget** and the **trace** (`agent/policies.py`, `trace.py`).
- **Conversation memory** (`app/memory/turn.py`): not a LangGraph feature here.
- **Evals** (`evals/`) and the **🟦MCP server** (`mcp/`).
- **The tool loop** in the multi-source chat: hand-written nodes, not `ToolNode`.

---

## 4. Interview cheat sheet

Format: topic, what the framework gives, what we used.

1. **Ingest.** Frameworks give document loaders. We used our own parsers and ingestion (`rag/parse.py`, `rag/ingest.py`).
2. **🟪Chunk.** 🟦LangChain gives `RecursiveCharacterTextSplitter`. We built our own and measured both: near-identical results, ours kept as the default ([ADR 0026](adr/0026-chunker-manual-or-langchain.md)).
3. **Embed.** LangChain gives the `Embeddings` interface. We call our own 🟪embedding function and wrap it in `OurEmbeddings` only for the optional path.
4. **Store.** LangChain gives `QdrantVectorStore`. We talk to 🟩Qdrant directly in the default path and use the wrapper only behind `RETRIEVAL_IMPL`.
5. **Search.** Frameworks give 🟪similarity search. We run our own search with a score threshold, and the optional LangChain path is dense only.
6. **Hybrid.** Not something we took from a framework. We fuse meaning and keyword search with `rrf_fuse` and can rerank (`rag/retrieve.py:163`, `rag/rerank.py:72`).
7. **Memory.** 🟦LangGraph gives state and the 🟪checkpointer, which is run memory, not chat memory. Our conversation memory is plain code (`app/memory/turn.py`).
8. **Tools and 🟦MCP.** LangChain gives `@tool`, `bind_tools` and the 🟪MCP adapters. We use `@tool` only in the optional 🟪agent, hand-write the tool loop in the chat graph, and run our own FastMCP server.
9. **🟪Agent and graph.** LangGraph gives `StateGraph`, 🟪conditional edges and a 🟪recursion limit. We use it for all three graphs; the prebuilt `create_agent` is optional and did worse on citations ([ADR 0028](adr/0028-agent-manual-or-prebuilt.md)).
10. **🟪Human approval.** LangGraph gives `interrupt()`, `Command(resume=...)` and a checkpointer. We use the Postgres saver and a derived 🟪thread id, and the write also goes through a tool that needs `confirm=True`.

---

## 5. Not verified in this document

- **Nothing was run to write this.** Line numbers and excerpts were read from commit `63c69bc`; the app, the tests and the 🟦LangChain paths were not started.
- **Behaviour claims** (what each node does) come from reading the code and docstrings, not from a traced run. The multi-chat and supervisor excerpts in 3.2 and 3.3 are condensed from the line ranges given.
- **Numbers** in 3.4 are copied from the ADRs and not re-measured here.
- **Not read in full:** `rag/`, `guardrails/` and `mcp/` internals. They are cited only by function name and line, to show they are plain code.
- **The E6 lab** was read, not run; it needs its own environment and a model key.
