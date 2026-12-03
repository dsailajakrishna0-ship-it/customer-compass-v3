# Code walkthrough: how LangGraph and LangChain are used in the Python app

> **Level:** intermediate; read the [Stage 3 guide](stages/03-langgraph-port.md) first for the plain-language story.
> **Reading time:** about 40 minutes. **Code layout:** the one introduced by [ADR 0048](adr/0048-agents-nodes-graphs-layout.md) (`apps/api-py/app/agent/` split into `agents/`, `nodes/`, `graphs/`, `runs/`, `runtime/`). Locations below are file and function names, not line numbers, because lines drift. Read [agents-and-nodes.md](agents-and-nodes.md) for the map.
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

**Is this an 🟪agent that decides, or a workflow?** Mostly a **workflow with model steps**: code fixes the order, and the Analyst, Reviewer and Task Drafter each make one model call and return text or a verdict. The parts that really decide are the **Reviewer's approve or revise** (it sends the Analyst back), the **supervisor** (it chooses the next specialist, but only from a list code allows) and the **tool-calling loops** (the chat graph's `agent` strategy, and the optional 🟪prebuilt agent), where the model chooses which tool to call and when to stop. See [agents-and-nodes.md](agents-and-nodes.md#do-our-agents-decide-or-only-call-a-model).

**The one-sentence design.** 🟦LangGraph runs the *order of steps* and the *pause*; our own code decides *what is safe*; 🟦LangChain is an optional second implementation we measured against ours and did not adopt as the default.

---

## 2. Terminology

Each row: the plain-words term (coloured), the exact API name where there is one, one line on what it is, and where it lives in our code.

### 2.1 LangGraph terms (a core dependency)

| Term | API name | What it is | Where in our code |
| --- | --- | --- | --- |
| **🟪State graph** | `StateGraph` | The object you add steps and arrows to, then compile into something runnable. | `workflow/graphs/account_review_graph.py` (`build_account_review_graph`, `build_approval_graph`), `workflow/graphs/multi_chat_graph.py`, `workflow/graphs/supervised_graph.py` |
| **State** | `AgentState` (a `TypedDict`) | The shared record every step reads and updates. Plain data only. | `workflow/state.py`: `AgentState`, `SupervisorState`, `MultiState` |
| **Node** | `add_node` | One step: an async function that takes the state and returns only the keys it changed. In our code each node is one file in `workflow/nodes/<graph>/`, marked `@plain_node` or `@agent_node(...)`. | `workflow/nodes/account_review/`: `classify`, `gather_evidence_node`, `analyze`, `review`, `draft`, ... (see section 2.4) |
| **Edge** | `add_edge` | A fixed arrow: after A, always B. | `workflow/graphs/account_review_graph.py`, `build_account_review_graph` |
| **🟪Conditional edge** | `add_conditional_edges` | An arrow chosen by a small function that reads the state and returns the next node name. | `after_classify` (`workflow/nodes/account_review/classify_node.py`), `after_review` (`review.py`), `after_approval` (`human_approval.py`) |
| **Start and end** | `START`, `END` | The graph's entry point and the stop marker. | `workflow/graphs/account_review_graph.py` (imports and the first and last edges) |
| **Compile** | `compile(checkpointer=...)` | Freezes the graph into a runnable object. Passing a 🟪checkpointer turns on saving. | `workflow/graphs/account_review_graph.py`: `build_account_review_graph` (none) and `build_approval_graph` (with one) |
| **🟪Checkpointer** | `AsyncPostgresSaver` | Saves the state after every step so a run can stop and continue later, even after a restart. | `runtime/checkpoint.py` (`get_checkpointer`) |
| **🟪Thread id** | `thread_id` | The key a saved run is stored under. Same id, same run. | `runtime/checkpoint.py` (`thread_id`), `workflow/runs/account_review_run.py` (`_thread_config`) |
| **Interrupt** | `interrupt()` | Stops the run at this node, saves it, and hands a payload to the caller. | `workflow/nodes/account_review/human_approval_node.py` |
| **Resume** | `Command(resume=...)` | Continues a saved run; the value becomes what `interrupt()` returns. | `workflow/runs/account_review_run.py` (`_resume_run`) |
| **🟪Recursion limit** | `recursion_limit` | A hard cap on node steps per run, a backstop against loops. | `RECURSION_LIMIT` in `workflow/runs/account_review_run.py` (30), `routes/multi_chat.py` (40), `workflow/runs/supervised_run.py` (100) |
| **Async invoke** | `ainvoke` | Runs the graph to its end (or to an interrupt). | `workflow/runs/account_review_run.py` (`_run_account_review`), `routes/multi_chat.py` (`run`) |
| **Run config** | `RunnableConfig` | A small dict passed to every node. We use it to carry our own per-run context (model, budget, trace). | `runtime/context.py` (`RunContext`), read by `ctx_of` in `workflow/nodes/common.py` |
| **🟪Tool node** | `ToolNode` | 🟦LangGraph's ready-made step that runs 🟪tool calls. **We do not use it**; our tool loop is hand-written nodes. | `workflow/nodes/multi_chat/run_tools_node.py` (`run_tools_node`) |

### 2.2 LangChain terms (the optional side, off by default)

| Term | API name | What it is | Where in our code |
| --- | --- | --- | --- |
| **Text splitter** | `RecursiveCharacterTextSplitter` | Cuts text into 🟪chunks, preferring paragraph and sentence breaks. | `frameworks/chunker.py:26-34` |
| **🟪Embeddings interface** | `Embeddings` | The shape 🟦LangChain expects from an embedding model. We wrap our own embedding function in an adapter. | `frameworks/retriever.py:42-66` (`OurEmbeddings`) |
| **🟪Vector store** | `QdrantVectorStore` | LangChain's wrapper over the 🟩Qdrant database for storing and searching vectors. | `frameworks/retriever.py:69-87`, search at 107-122 |
| **🟪Chat model** | `BaseChatModel` | The shape LangChain expects from a model. Ours is an adapter that forwards to our own gateway. | `frameworks/langchain_agent.py` (`GatewayChatModel`) |
| **Tool decorator** | `@tool` | Turns a function into a tool a model can call. | `frameworks/langchain_agent.py` (`_tools`) |
| **🟪Bind tools** | `bind_tools` | Tells a chat model which tools it may call. | `frameworks/langchain_agent.py` (`GatewayChatModel.bind_tools`) |
| **Prebuilt 🟪agent** | `create_agent` | A ready-made loop: model picks a tool, tool runs, repeat until the model answers. | `frameworks/langchain_agent.py` (`research_node`) |
| **Messages** | `HumanMessage` and friends | The typed objects a LangChain agent reads and writes. | `frameworks/langchain_agent.py` (`research_node`) |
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
| **🟪Tool calling** | The model asks for a function to be run, with arguments. | `agents/knowledge_agent.py`, `workflow/nodes/multi_chat/run_tools_node.py`, `frameworks/langchain_agent.py` |
| **🟪Agent** | A role with its own prompt and one model call; some also choose actions. Ours choose from a fixed menu inside code limits. | `agents/` (one file per agent); see section 2.4 |
| **🟪Human approval** | A person confirms before anything is written. | `workflow/nodes/account_review/human_approval_node.py`, `routes/agent.py` |
| **🟪Guardrails** | Checks on what goes into and out of a model. | `guardrails/prompt_guard.py:85, 188, 223` |
| **🟪Prompt injection** | Text that tries to give the model new orders. | `guard_input`, `scan_and_neutralize`, `wrap_untrusted_context` |
| **Citations** | Labels (E1, E2) that tie each claim to a piece of evidence. | `workflow/nodes/common.py` (`add_item`), `agents/analyst_agent.py` (`unknown_citations`) |
| **🟪Structured output** | The model returns data in a fixed shape, not free text. | `agents/analyst_agent.py` and `agents/reviewer_agent.py` (the parsers) |
| **🟪LLM gateway** | One internal function every model call passes through (fallback, retries, usage). | `llm/gateway.py:198` |
| **🟪Query routing** | Choosing which source answers a question. | `workflow/nodes/multi_chat/ask_router_node.py` (`ask_router_node`) |
| **🟦MCP** | Model Context Protocol: a standard way to expose tools, resources and prompts. | `mcp/server.py`, `mcp/tools.py` |

### 2.4 Nodes versus agents: how to tell

A node is a step of a graph. An agent is a role: a prompt, one model call and a reply parser. They are different things, and the same function is never both: a node may *run* an agent, but it is still a node. The name says which: **`_agent`** for agents, **`_node`** for nodes, **`_graph`** for graphs, **`_run`** for run modules.

| | **Node** | **🟪Agent** | **Graph** |
| --- | --- | --- | --- |
| What it is | One step: `async def f(state[, config])` returning the keys it changed | A role with its own 🟪system prompt and one model call | The nodes joined by edges, compiled |
| Where | `app/agent/workflow/nodes/<graph>/<verb>_node.py`, one per file | `app/agent/agents/<role>_agent.py` | `app/agent/workflow/graphs/<name>_graph.py` |
| How to recognise it | Name ends `_node`; `@plain_node` or `@agent_node("analyst")` on the function; listed in the graph's `NODES` | Name ends `_agent`; entry point `run_<role>_agent`; prompt constant `<ROLE>_SYSTEM_PROMPT` | Name ends `_graph`; builder `build_<name>_graph`; the `NODES` dict and the `add_edge` lines |
| Example | `analyze_node` runs the Analyst; `classify_node` is plain code | `analyst_agent.py` (`run_analyst_agent`), `reviewer_agent.py` | `account_review_graph.py` |

Nothing about a Python function makes it a node: it becomes one only when a graph file passes it to `graph.add_node("name", function)`. So the name, the marker and a test (`tests/agent_internals/test_agent_conventions.py`) all say it.

**Debugging a flow like `analyst -> analyst`.** The strings in `add_node` ("analyst", "analyze") are persisted names and are not renamed, so the logs and spans say the rest. Every node run writes one log line and its step spans carry the same fields (never the API response):

```text
node_run node_function=analyze_node node_kind=agent agent_role=analyst graph_node=analyze status=ok duration_ms=412
node_run node_function=propose_action_node node_kind=agent agent_role=analyst graph_node=analyst status=ok duration_ms=431
```

Span attributes: `agent.node.function`, `agent.node.kind` (`agent` or `plain`), `agent.node.agent_role`, `agent.node.graph_name`. Two lines with the same `graph_node=analyst` but different `node_function` mean one node calling another (the supervised team's `propose_action_node` runs `analyze_node`).

**How to tell when 🟦LangChain is used next to 🟦LangGraph.** LangGraph is the graph: `StateGraph`, `add_node`, `add_edge`, `interrupt`. LangChain appears only in `app/frameworks/` (`langchain_agent.py`, `chunker.py`, `retriever.py`) and is off by default (`AGENT_IMPL=manual`). If a file imports `langchain_core.tools`, `langchain.agents` or `create_agent`, that piece is LangChain; everything under `agent/` imports only `langgraph` and `langchain_core.runnables.RunnableConfig`.

The node **names** (the strings in `add_node`) are saved in Postgres with paused runs and appear in traces and API responses, so they are never renamed, even where the function name is clearer: the node `evidence` is run by `gather_evidence_node`, and the supervised team's node `analyst` by `propose_action_node`.

**Which of the 🟪agents decide?** The Reviewer (approve or revise), the Supervisor (picks the next specialist inside an allowed list), the chat Knowledge agent (chooses which 🟪knowledge base to search, how often, and when to stop). The Analyst, Task Drafter and Answerer write text; the order they run in is decided by code.

---

### 2.5 The file call flow: who calls whom

This is the account review use case from the HTTP request to the model call, one arrow per call. Every path is under `apps/api-py/app/`.

```text
POST /agent/recommend
  -> routes/agent.py                                   the HTTP route: receives the request
  -> agent/workflow/runs/account_review_run.py         the run file: run_account_review builds the graph, runs it, handles pause and resume
  -> agent/workflow/graphs/account_review_graph.py     the graph file: add_node and add_edge, the shape of the workflow
  -> LangGraph runs the nodes in the order of the graph:
       classify_node.py                 plain node: is the request in scope
       -> gather_evidence_node.py       plain node: CRM facts
       -> search_documents_node.py      plain node: document search
       -> analyze_node.py               agent node -> agents/analyst_agent.py       -> LLM gateway (the model call)
       -> review_node.py                agent node -> agents/reviewer_agent.py      -> LLM gateway
            "revise" -> prepare_revision_node.py -> back to analyze_node.py (a limited loop)
       -> draft_node.py                 agent node -> agents/task_drafter_agent.py  -> LLM gateway
       -> END of part one: the state is saved in Postgres
POST /agent/confirm
  -> routes/agent.py -> account_review_run.py (resume_run)
  -> human_approval_node.py             plain node: the pause; the answer arrives here
  -> write_node.py                      plain node: creates the task, only after a yes
```

How to read it:
- **Run file:** starts the graph and manages the pause. It contains no steps.
- **Graph file:** says which node follows which. It contains no model calls.
- **Node files:** each does one step. The three agent nodes hand over to one agent file each.
- **🟪Agent files:** hold the prompt, the one model call and the reply parser.
- **Support files:** `agent/runtime/` holds the limits, the trace, the checkpointer and the run context. `agent/workflow/state.py` holds the shared state that travels between nodes.

The other two use cases follow the same pattern: the supervised team goes `supervised_run.py -> supervised_graph.py -> propose_action_node / check_proposal_node ...`, and multi-source chat is `multi_chat_graph.py` (its route still builds the run itself and has no separate run file).

Read from the code at the PR #122 commit; not run end to end.

## 3. Walkthrough, in execution order

### 3.1 The account follow-up agent (LangGraph)

**Entry.** `POST /agent/recommend` (`routes/agent.py`). First a plain-code check, `needs_agent` (`runtime/policies.py`), sends simple questions to the ordinary chat. Only analysis requests run the graph. `make_llm` (`routes/agent.py`) builds the model callable. A missing key becomes a clear 503, not a stack trace.

**Why two graphs.** `build_account_review_graph()` (`workflow/graphs/account_review_graph.py`) has **no 🟪checkpointer**: Part 1 runs once and is thrown away. `build_approval_graph(checkpointer)` (same file) has one: Part 2 holds only the gate and the write. Part 2 is saved under a 🟪thread id derived from the company and the note, because the API contract has no run id ([ADR 0018](adr/0018-langgraph-graph-and-resume.md), amendment).

The shape of Part 1, as written in `workflow/graphs/account_review_graph.py` (the nodes are registered from the `NODES` dict just above it):

```python
    graph.add_edge(START, "classify")
    graph.add_conditional_edges("classify", after_classify, ["evidence", END])
    graph.add_edge("evidence", "documents")
    graph.add_edge("documents", "analyze")
    graph.add_edge("analyze", "review")
    graph.add_conditional_edges(
        "review", after_review, {"draft": "draft", "revise": "prepare_revision"}
    )
    graph.add_edge("prepare_revision", "analyze")
    graph.add_edge("draft", END)
```

| Step | What it does | State out | Code |
| --- | --- | --- | --- |
| Start | `run_account_review` / `_run_account_review` (`workflow/runs/account_review_run.py`) builds a `RunContext` (model, limits, step budget, trace) and runs Part 1 with `ainvoke` under a time limit. The context travels in `config["configurable"]["ctx"]`, so it is never saved in state. | in: `message` | `workflow/runs/account_review_run.py` |
| `classify` | Runs the input guard on the request, then finds the company. No company: `status = company_not_found`, stop. | `question_finding`, `company`, `company_names`, `status` | `workflow/nodes/account_review/classify_node.py` (`classify`, `after_classify`) |
| `evidence` | Reads CRM facts and interactions. Each item gets a label (E1, E2...) and its text is scanned for injected instructions. The graph name is `evidence`; the function is `gather_evidence_node`. | `evidence`, `findings` | `workflow/nodes/account_review/gather_evidence_node.py`, `add_item` in `workflow/nodes/common.py` |
| `documents` | 🟪Retrieves document 🟪chunks for the request and adds them as more evidence. This is our retrieval, not 🟦LangChain. The function is `search_documents_node`. | `evidence` (more items) | `workflow/nodes/account_review/search_documents_node.py` |
| `analyze` | The Analyst 🟪agent proposes one action. It sees evidence only inside an "untrusted data" wrapper. It cannot call tools or choose the next step. | `recommendation` | `workflow/nodes/account_review/analyze_node.py` runs `agents/analyst_agent.py` (`run_analyst_agent`) |
| `review` | The Reviewer agent returns approve or revise. Two **code** rules run too: an unknown citation, or no citation at all, forces revise. | `review` | `workflow/nodes/account_review/review_node.py` runs `agents/reviewer_agent.py` (`run_reviewer_agent`); `unknown_citations` is in `agents/analyst_agent.py` |
| `after_review` | Approved, or revisions used up (limit 1): go to `draft`. Otherwise `prepare_revision` copies the reasons into `feedback` and loops back to `analyze`. | `feedback`, `revisions` | `after_review` in `review_node.py`; `workflow/nodes/account_review/prepare_revision_node.py` |
| `draft` | The Task Drafter writes the note. Output scans check the action, rationale and note (injection, other customers' names). | `task_note`, `output_findings`, `flagged`, `status = completed` | `workflow/nodes/account_review/draft_node.py` runs `agents/task_drafter_agent.py` (`run_task_drafter_agent`) |

Each node also spends from a step budget (`RunBudget.spend`, `runtime/policies.py`), which raises when the run passes 8 steps or 180 seconds (`AgentLimits`, same file). `Trace.record` (`runtime/trace.py`) writes each step to the trace the user sees and to a span.

**The pause.** When Part 1 completes, `_pause_at_gate` (`workflow/runs/account_review_run.py`) runs the approval graph with the finished state under the derived thread id. It builds the config with `_thread_config`, adds the run context, and calls `_approval_graph(saver).ainvoke(final, config=config)`.

The `human_approval` node (`workflow/nodes/account_review/human_approval_node.py`) calls `interrupt(...)`:

```python
    answer = interrupt({"proposedNote": note.neutralized_text})
    return {"approved": bool(answer.get("confirm"))}
```

🟦LangGraph saves the state to Postgres through `AsyncPostgresSaver` (`runtime/checkpoint.py`: a pool of 1 to 3 connections, autocommit, `await saver.setup()` creates the tables) and returns control. Nothing has been written to the CRM. The HTTP response carries the evidence, recommendation, review, trace and proposed note.

**The 🟪thread id.** `thread_id` in `runtime/checkpoint.py` hashes the company name and the note:

```python
key = f"{company_name.strip().casefold()}|{note.strip()}"
return "followup-" + hashlib.sha256(key.encode()).hexdigest()[:32]
```

The confirm request already carries both, so the API needs no new field. Edit the note and the id changes, so the saved run is not found (see the fallback below).

**The resume.** `POST /agent/confirm` (`routes/agent.py`) scans the note again, then calls `resume_run` (`workflow/runs/account_review_run.py`, body in `_resume_run`):

```python
    snapshot = await graph.aget_state(config)
    if snapshot.next != ("human_approval",):
        return None
    final = await graph.ainvoke(Command(resume={"confirm": confirm}), config=config)
```

`interrupt()` now returns `{"confirm": ...}`. `after_approval` (`workflow/nodes/account_review/human_approval_node.py`) goes to `write` on true and to `END` on false. `write` (`workflow/nodes/account_review/write_node.py`) is the **only** node that changes anything. If no saved run is found (restart without the database, edited note) the route falls back to writing directly on confirm or declining.

**Where 🟪guardrails and the gate sit.** Guards are plain code called *inside* nodes: the input guard in `classify`, text scans in `evidence`, output scans in `draft`, and a second scan in the confirm route. They are not graph features. The confirm gate is a graph node, but the write also goes through a tool that takes `confirm=True` (`workflow/nodes/account_review/write_node.py`). Two layers, on purpose.

**Why this way.** LangGraph gives us the step order, the loop with a limit, the saved pause and the resume. It does *not* give us safety, and we did not hand safety to it. See [ADR 0018](adr/0018-langgraph-graph-and-resume.md).

### 3.2 The multi-source chat graph (LangGraph)

Files: `workflow/graphs/multi_chat_graph.py` (the shape), `workflow/nodes/multi_chat/` (one file per node), `routes/multi_chat.py` (the request model, `run` and the endpoint). One graph with three strategies ([ADR 0030](adr/0030-multi-source-strategies-as-a-graph.md)), compiled once with no checkpointer (it has no pause). Edges from `build_multi_chat_graph`, condensed:

```python
graph.add_edge(START, "guard")
graph.add_conditional_edges("guard", by_strategy, ["router", "plan_all", "agent_turn"])
graph.add_conditional_edges("router", after_router, ["search", "respond"])
graph.add_conditional_edges("agent_turn", after_agent_turn, ["run_tools", "finish"])
graph.add_conditional_edges("run_tools", after_tools, ["agent_turn", "force_final"])
```

| Strategy | Path | Notes |
| --- | --- | --- |
| `route` | `guard` → `router` → `search` or straight to `respond` → `END` | `ask_router_node` asks a model which source; `after_router` branches. |
| `all` | `guard` → `plan_all` → `search` → `respond` → `END` | Always searches both; no routing call. |
| `agent` | `guard` → `agent_turn` ⇄ `run_tools` → `finish` | A cycle. `after_tools` sends it to `force_final` when the step limit is hit, so the user still gets an answer. |

State is `MultiState` (`workflow/state.py`). `run` (`routes/multi_chat.py`) calls `ainvoke` with `RECURSION_LIMIT = 40`. The agent loop is hand-written: `agent_turn` asks the model (through `agents/knowledge_agent.py`), `run_tools` runs the requested tools, and there is **no `ToolNode`**. We kept the loop visible so the step limit and tracing stay in our code.

### 3.3 The supervisor and specialists (LangGraph)

Files: `workflow/graphs/supervised_graph.py`, `workflow/nodes/supervised/` and `workflow/runs/supervised_run.py` ([ADR 0033](adr/0033-supervisor-with-specialist-agents.md)). A supervisor node picks the next specialist; every specialist hands control back to it. From `build_supervised_graph`, condensed:

```python
graph.add_edge(START, "supervisor")
graph.add_conditional_edges(
    "supervisor", after_supervisor, {**{name: name for name in SPECIALISTS}, FINISH: END}
)
for name in SPECIALISTS:
    graph.add_edge(name, "supervisor")  # every specialist hands control back
```

The important part is `allowed()` in `workflow/nodes/supervised/rules.py`: the model may *choose*, but only among the specialists whose preconditions code says are met. The analyst needs evidence, the reviewer needs a recommendation, the drafter needs a reviewed recommendation that was approved or is out of revisions, and `FINISH` needs the note. The `supervisor` graph node (the function `choose_next_node`) works within that list; the model is asked through `agents/supervisor_agent.py`. `MAX_RESEARCH` (`rules.py`) caps extra research. `_run` in `workflow/runs/supervised_run.py` reuses `account_review._pause_at_gate`, so task mode stops at the **same** approval gate and resumes through the same route. Answer mode ends in an `answerer`, with no gate because nothing is written. The supervised team's graph names (`analyst`, `reviewer`, `drafter`, `answerer`, `researcher`, `crm_facts`) are run by the functions `propose_action_node`, `check_proposal_node`, `draft_note_node`, `answer_question_node`, `research_node` and `load_crm_facts_node`.

### 3.4 The LangChain side: three seams (optional)

LangChain is not in `pyproject.toml` or `uv.lock`. It installs from `evals/requirements-frameworks.txt`, and `require()` (`frameworks/__init__.py:23`) imports a package lazily. Three settings choose the implementation (`config.py:117-123`); each defaults to `manual`.

| Seam | Where it is read | LangChain implementation | What it replaces |
| --- | --- | --- | --- |
| `CHUNKER_IMPL` | `rag/chunking.py:31` | `frameworks/chunker.py`: `RecursiveCharacterTextSplitter(... add_start_index=True ...)` then `create_documents` (26-34) | our chunker |
| `RETRIEVAL_IMPL` | `rag/retrieve.py:282-287` | `frameworks/retriever.py`: `OurEmbeddings` adapter, `QdrantVectorStore`, `similarity_search_with_score` with `score_threshold` (107-122). Dense only: no keyword half, no fusion, no 🟪reranker. | `retrieve_relevant_chunks` |
| `AGENT_IMPL` | `workflow/runs/account_review_run.py` (`_part_one_graph`) | `frameworks/langchain_agent.py`: `GatewayChatModel` over our gateway, three `@tool` functions, `create_agent`, `ainvoke` with `AGENT_RECURSION_LIMIT = 24` | the **analyst** step, through `build_graph_frameworks` |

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
- **Safety still wraps it.** The agent sees the request only as the input guard left it, with injection phrases redacted (the code comment in `frameworks/langchain_agent.py` says so), and the same reviewer and output scans run afterwards. `rag/ingest.py` adds framework metadata when this seam is on.
- **What the measurements said.** Chunker: 33 chunks for ours and 34 for LangChain over 19 documents; ours cut a word on 6 of 33 chunks; LangChain's recall was better by 1 of 36 questions; we kept ours for parity with the Java edition ([ADR 0026](adr/0026-chunker-manual-or-langchain.md)). Retrieval: ours wins, and the LangChain version needed about 2.7 times the code ([ADR 0027](adr/0027-retrieval-manual-or-langchain.md)). Agent: valid citations on 14 of 14 for ours against 8 of 13 for the 🟪prebuilt agent ([ADR 0028](adr/0028-agent-manual-or-prebuilt.md)). Each decision kept `manual` as the default. These numbers are copied from the ADRs; this document did not re-run them.

### 3.5 The MCP adapters lab (E6)

`comparisons/mcp-client/withLangGraph/mcp_tools_with_langgraph.py` is a **client-side** lab ([ADR 0047](adr/0047-mcp-resources-prompts-and-adapters.md)). It connects with `MultiServerMCPClient` (line 28), loads tools with `get_tools` (33), resources with `get_resources` (38) and the 🟪prompt with `get_prompt` (43), and hands the tools to `create_agent` (48). The 🟦MCP **server** is our own FastMCP code in `mcp/server.py` and `mcp/tools.py`; the adapters never touch it. The tools come from our OpenAPI generation ([ADR 0046](adr/0046-tools-generated-from-openapi.md)). The lab runs in its own environment, so it adds nothing to the app's dependencies.

### 3.6 What is NOT LangGraph or LangChain

These stay ordinary code, on purpose:

- **The 🟪LLM gateway** (`llm/gateway.py`): fallback, retries and usage.
- **🟪Retrieval, 🟪hybrid search, the 🟪reranker and ingestion** (`rag/retrieve.py`, `rerank.py`, `ingest.py`, `parse.py`, `embeddings.py`), unless a seam above is turned on.
- **🟪Guardrails** (`guardrails/`): detection, neutralising and output scans.
- **The step and time budget** and the **trace** (`runtime/policies.py`, `runtime/trace.py`).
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

- **Nothing was run to write the original text.** Excerpts were read from the code; the app and the 🟦LangChain paths were not started. After the layout change in [ADR 0048](adr/0048-agents-nodes-graphs-layout.md) the paths in this document were updated by hand and checked by search; the automated test suite passed on the new layout, and a before/after dump of every graph's nodes and edges was identical.
- **Behaviour claims** (what each node does) come from reading the code and docstrings, not from a traced run. The multi-chat and supervisor excerpts in 3.2 and 3.3 are condensed from the line ranges given.
- **Numbers** in 3.4 are copied from the ADRs and not re-measured here.
- **Not read in full:** `rag/`, `guardrails/` and `mcp/` internals. They are cited only by function name and line, to show they are plain code.
- **The E6 lab** was read, not run; it needs its own environment and a model key.
