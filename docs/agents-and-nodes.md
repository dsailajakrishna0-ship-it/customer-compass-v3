# Agents, nodes and graphs: where they live and how to tell them apart

This is the map of `apps/api-py/app/agent/`. It answers three questions a reader of the LangGraph code keeps asking:

1. **Which file is a node, which is an agent, which is the graph?**
2. **When a flow reads `analyst -> analyst`, which one is each?**
3. **Does an "agent" here make decisions, or does it only call a model with a prompt?**

The layout and names are decided in [ADR 0048](adr/0048-agents-nodes-graphs-layout.md). Behaviour did not change: the graph shapes, the prompts, the node names and every API response are the same.

## The four things, and the suffix that names each

| Thing | What it is | Where it lives | Name | How to recognise it |
| --- | --- | --- | --- | --- |
| **Agent** | A role: one system prompt, one model call (`llm(role, prompt, messages)`) and a parser for the reply. It knows nothing about what runs before or after it. | `app/agent/agents/<role>_agent.py` | `analyst_agent.py`, entry point `run_analyst_agent` | `_agent` |
| **Node** | One step of a graph: a function that reads the state and returns the part it changed. A node may run an agent, or may be plain code (a CRM lookup, a scan, a write). | `app/agent/workflow/nodes/<graph>/<verb>_node.py`, one node per file | `analyze_node.py`, function `analyze_node` | `_node`, plus the marker `@plain_node` or `@agent_node("analyst")` |
| **Graph** | The nodes joined by edges, compiled. It is where the shape of a run is written down. | `app/agent/workflow/graphs/<name>_graph.py` | `account_review_graph.py`, builder `build_account_review_graph` | `_graph`; the `NODES` dict lists every node |
| **Run** | The code around a graph: the per-run context, limits, timeout, the pause at the approval gate and the response shape. | `app/agent/workflow/runs/<name>_run.py` | `account_review_run.py` | `_run` |

Nothing about a Python function makes it a LangGraph node. A function becomes one only when a graph file passes it to `graph.add_node("name", function)`. So the name, the marker and a test all say it.

## The tree

```text
app/agent/
  agents/                      the agents (a role + a prompt + a reply parser)
    common.py                    AgentRole, LlmCall, parse_json_object, labels_in (shared, not an agent)
    analyst_agent.py             run_analyst_agent       recommends one next action from the evidence
    reviewer_agent.py            run_reviewer_agent      checks the proposal; verdict approve / revise
    task_drafter_agent.py        run_task_drafter_agent  writes the follow-up note
    supervisor_agent.py          run_supervisor_agent    proposes which specialist works next
    answerer_agent.py            run_answerer_agent      answers a plain question, citing the evidence
    knowledge_agent.py           run_knowledge_agent     the tool-calling agent of POST /chat/multi
  workflow/                    everything that is a LangGraph workflow
    state.py                     AgentState, SupervisorState, MultiState
    graphs/
      account_review_graph.py      build_account_review_graph, build_approval_graph
      supervised_graph.py          build_supervised_graph
      multi_chat_graph.py          build_multi_chat_graph
    nodes/
      markers.py                   @plain_node, @agent_node (and the per-run log line)
      common.py                    helpers the nodes share (not nodes)
      account_review/              classify_node, gather_evidence_node, search_documents_node,
                                   analyze_node, review_node, prepare_revision_node, draft_node,
                                   human_approval_node, write_node
      supervised/                  choose_next_node, load_crm_facts_node, research_node,
                                   propose_action_node, check_proposal_node, draft_note_node,
                                   answer_question_node  (+ rules.py)
      multi_chat/                  guard_node, ask_router_node, plan_all_node, search_node,
                                   respond_node, agent_turn_node, run_tools_node,
                                   force_final_node, finish_node  (+ helpers.py)
    runs/
      account_review_run.py        run_account_review, resume_run
      supervised_run.py            run_supervised
  runtime/                     infrastructure: limits and budget (policies.py), trace.py,
                               checkpoint.py, context.py (RunContext), node_info.py
app/frameworks/
  langchain_agent.py           the optional LangChain prebuilt-agent side (was frameworks/agent.py)
```

What moved where: `agents.py` became the `agents/` package; `workflow.py` became `workflow/graphs/account_review_graph.py` + `workflow/nodes/account_review/` + `workflow/runs/account_review_run.py`; `supervisor.py` became the same three pieces for the supervised graph; the graph in `routes/multi_chat.py` became `multi_chat_graph.py` + `nodes/multi_chat/` (the route keeps the request model, `run` and the endpoint); `checkpoint.py`, `policies.py` and `trace.py` moved into `runtime/`.

## Naming rules

Names are PEP 8 (snake_case modules and functions, CapWords classes, UPPER_SNAKE constants, a leading underscore for private helpers) **plus a role suffix**, so a name tells which kind of thing it is while you debug.

- Agents: module `<role>_agent.py`, entry point `run_<role>_agent`.
- Nodes: module and function `<verb>_node` (`analyze_node`, `human_approval_node`). One node per file, named after its function.
- Graphs: module `<name>_graph.py`, builder `build_<name>_graph`. Runs: module `<name>_run.py`.
- No name has two kinds: a function ending `_node` is only a node, `_agent` only an agent. Where an agent and a node would be easy to mix up, they get different words as well as different suffixes: the supervised team's `analyst` step is `propose_action_node`, which runs `analyze_node`, which runs `run_analyst_agent`.

### The graph node names are not Python names

The strings passed to `graph.add_node("analyze", analyze_node)` (`"classify"`, `"evidence"`, `"documents"`, `"analyze"`, `"human_approval"`, `"supervisor"`, `"researcher"`, and so on) are a different thing from the function names:

- they are written into the **Postgres checkpoints** of paused runs, so a run paused before a rename could not be resumed after it;
- they appear in **traces**, **API responses** and tests.

So the strings are never renamed, even where the function name is clearer (`"evidence"` is run by `gather_evidence_node`, `"analyst"` by `propose_action_node`). The convention test pins the full list; adding a node means adding its name there, and nobody edits an existing one. The suffix rule is about the Python names only.

## Debugging a flow: logs and spans say which node it is

Because the persisted names cannot change, every node run says what it is in the logs and in the OpenTelemetry spans (never in an API response or in the trace the user sees).

One log line per node run, from the logger `app.agent.node`:

```text
node_run node_function=analyze_node node_kind=agent agent_role=analyst graph_node=analyze status=ok duration_ms=412
node_run node_function=propose_action_node node_kind=agent agent_role=analyst graph_node=analyst status=ok duration_ms=431
node_run node_function=human_approval_node node_kind=plain agent_role=- graph_node=human_approval status=paused duration_ms=3
```

- `node_function`: the Python function. `node_kind`: `agent` or `plain`. `agent_role`: the agent(s) the node runs, `-` for a plain node.
- `graph_node`: the persisted name string the graph registered it under.
- `status`: `ok`, `error`, or `paused` (the approval gate).
- When one node calls another (the supervised `propose_action_node` runs `analyze_node`), both lines appear with the same `graph_node`.

Each step span of an agent run (the spans created for the trace steps, such as `Analyst agent`) also carries `agent.node.function`, `agent.node.kind`, `agent.node.agent_role` and `agent.node.graph_name`. The `trace` array in the API response keeps its original fields.

## How the convention is enforced

`tests/agent_internals/test_agent_conventions.py` fails when:

- a graph node name changes (the persisted list is pinned);
- a node function is not async, not snake_case, does not end in `_node`, or has no `@plain_node` / `@agent_node(...)` marker;
- a node is not in `workflow/nodes/` in a file named after it, or a node file holds more than one node;
- a marked function is in no graph;
- an agent name given to `@agent_node` is not a real role;
- a file in `agents/` does not end in `_agent.py` or lacks `run_<role>_agent`; a graph file does not end in `_graph.py` or has no `build_<name>_graph`; a run file does not end in `_run.py`;
- names break PEP 8, or the same name is defined as two kinds of thing;
- a node file builds a graph (graphs are declared only in `workflow/graphs/`).

`tests/agent_internals/test_node_observability.py` checks the log line and the span attributes, and that the trace the user sees did not gain a field.

## Adding a node or an agent

- **A node:** create `workflow/nodes/<graph>/<verb>_node.py` with one async function of the same name, mark it, add it to the graph's `NODES` and its edges in `workflow/graphs/<name>_graph.py`, and add its graph name to `PERSISTED_NAMES` in the convention test.
- **An agent:** create `agents/<role>_agent.py` with the prompt, the reply parser (fail closed when the reply cannot be read) and `run_<role>_agent`; add the role to `AgentRole` in `agents/common.py` and re-export it in `agents/__init__.py`. Then call it from a node marked `@agent_node("<role>")`.

## Do our agents decide, or only call a model?

Mostly they call a model once and parse the reply; the order of steps is decided by code. That is a **workflow with model steps**. A smaller part really decides:

| Piece | Does it decide? | What it decides | What limits it (code) |
| --- | --- | --- | --- |
| Analyst (`agents/analyst_agent.py`) | No: writes a proposal | The recommended action and its rationale | The Reviewer, and a code rule that citations must exist |
| Reviewer (`agents/reviewer_agent.py`) | **Yes, a verdict** | approve, or revise (sends the Analyst back) | At most `max_revisions` loops; an unreadable reply counts as revise |
| Task Drafter (`agents/task_drafter_agent.py`) | No: writes text | The follow-up note | Output guard; nothing is written before the user confirms |
| Supervisor (`agents/supervisor_agent.py`) | **Yes, a choice** | Which specialist works next, and the researcher's search words | Only specialists on the allowed list; a bad answer falls back to the fixed pipeline's next step; turn limit |
| Answerer (`agents/answerer_agent.py`) | No: writes text | The answer to a plain question | An answer citing no real evidence label is replaced by "could not find" |
| Knowledge agent (`agents/knowledge_agent.py`) | **Yes, a loop** | Which knowledge base to search, how often, when to stop and answer | At most 4 tool turns and 4 calls per reply, then one forced plain answer |
| Prebuilt agent (`frameworks/langchain_agent.py`, optional) | **Yes, a loop** | Which evidence tools to call and when to stop | Step budget, timeout, recursion limit |

Also deterministic and not an agent: choosing the team (`mode_of`), the approval gate and the write. See [agent-boundaries.md](agent-boundaries.md) for what an agent may never do.

## Not verified

- Behaviour is checked by the existing suites and a before/after dump of every graph's nodes and edges (identical); nothing was run against a real model key.
- The Java edition has its own layout and was not changed; a note about a matching convention is in the [roadmap](roadmap.md) follow-ups.
- The diagram sources in `docs/diagrams/` were edited for the new paths, but the PNGs in `docs/img/diagrams/` were not re-rendered (that needs Docker and a large image).
