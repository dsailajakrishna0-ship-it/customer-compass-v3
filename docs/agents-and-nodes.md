# Agents, nodes and graphs: where they live and how to tell them apart

This is the map of `apps/api-py/app/agent/`. It answers two questions a reader of the LangGraph code keeps asking:

1. **Which file is a node, which is an agent, which is the graph?**
2. **Does an "agent" here make decisions, or does it only call a model with a prompt?**

The layout and names were reorganised in ADR [0048](adr/0048-agents-nodes-graphs-layout.md). Behaviour did not change: the graph shapes, the prompts, the node names and every test result are the same.

## The four things

| Thing | What it is | Where it lives | How to recognise it |
| --- | --- | --- | --- |
| **Agent** | A role: one system prompt, one model call (`llm(role, prompt, messages)`) and a parser for the reply. It has no idea what runs before or after it. | `app/agent/agents/<role>.py` | The path `agents/`. Its entry point is `run_<role>`. |
| **Node** | One step of a graph: a function that reads the state and returns the part it changed. A node may run an agent, or may be plain code (a CRM lookup, a scan, a write). | `app/agent/nodes/<graph>/<function>.py`, one node per file | The path `nodes/`, and the marker above the function: `@plain_node` or `@agent_node("analyst")`. |
| **Graph** | The nodes joined by edges, compiled. It is where the shape of a run is written down. | `app/agent/graphs/<graph>.py` | The path `graphs/`. The `NODES` dict lists every node and its graph name. |
| **Run** | The code around a graph: the per-run context, limits, timeout, the pause at the approval gate and the response shape. | `app/agent/runs/<graph>.py` | The path `runs/`. |

Nothing about a Python function makes it a LangGraph node. A function becomes a node only when a graph file passes it to `graph.add_node("name", function)`. So we put the answer on the function (the marker) and enforce it with a test.

## The tree

```text
app/agent/
  agents/                      the agents (a role + a prompt + a reply parser)
    common.py                    AgentRole, LlmCall, parse_json_object, labels_in (shared, not an agent)
    analyst.py                   run_analyst        recommends one next action from the evidence
    reviewer.py                  run_reviewer       checks the proposal; verdict approve / revise
    task_drafter.py              run_task_drafter   writes the follow-up note
    supervisor.py                run_supervisor     proposes which specialist works next
    answerer.py                  run_answerer       answers a plain question, citing the evidence
    knowledge.py                 run_knowledge      the tool-calling agent of POST /chat/multi
  nodes/                       the nodes, one file each
    markers.py                   @plain_node, @agent_node
    common.py                    helpers the nodes share (not nodes)
    account_review/              classify, gather_evidence, search_documents, analyze, review,
                                 prepare_revision, draft, human_approval, write
    supervised/                  choose_next, load_crm_facts, research, propose_action,
                                 check_proposal, draft_note, answer_question  (+ rules.py)
    multi_chat/                  guard, ask_router, plan_all, search, respond, agent_turn,
                                 run_tools, force_final, finish  (+ helpers.py)
  graphs/                      the graphs
    account_review.py            part 1 and the approval part (build_graph, build_approval_graph)
    supervised.py                the supervisor and its specialists
    multi_chat.py                the three strategies of POST /chat/multi
  runs/                        the entry points
    account_review.py            run_account_review, resume_run
    supervised.py                run_supervised
  runtime/                     limits and budget (policies.py), trace.py, checkpoint.py, context.py
  state.py                     AgentState, SupervisorState, MultiState
app/frameworks/
  langchain_agent.py           the optional LangChain prebuilt-agent side (was frameworks/agent.py)
```

What moved where: `agents.py` became the `agents/` package; `workflow.py` became `graphs/account_review.py` + `nodes/account_review/` + `runs/account_review.py`; `supervisor.py` became `graphs/supervised.py` + `nodes/supervised/` + `runs/supervised.py`; the graph in `routes/multi_chat.py` became `graphs/multi_chat.py` + `nodes/multi_chat/` (the route keeps the request model, `run` and the endpoint); `checkpoint.py`, `policies.py` and `trace.py` moved into `runtime/`.

## Naming rules

Names follow PEP 8. We do not use `_agent` or `_node` suffixes: the path, the marker and the test already say what a thing is.

- Modules: lowercase `snake_case`, named for what they hold (`agents/analyst.py`, `nodes/account_review/analyze.py`).
- Functions: `snake_case` verb phrases (`analyze`, `review`, `draft`, `run_analyst`). A node file holds one node and is named after its function.
- Classes: `CapWords` (`Recommendation`, `Review`, `Proposal`, `RunContext`).
- Constants: `UPPER_SNAKE` (`MAX_RESEARCH`, `ANALYST_SYSTEM_PROMPT`). Private helpers start with an underscore.
- No collisions: no function or file name is used both in `agents/` and in `nodes/`. Where an agent and a node would share a name, the node takes a clearer verb: the supervised team's `analyst` step is the node `propose_action` and the agent is `agents/analyst.py`.

### The graph node names are not Python names

The strings passed to `graph.add_node("analyze", analyze)` (`"classify"`, `"evidence"`, `"documents"`, `"analyze"`, `"human_approval"`, `"supervisor"`, `"researcher"`, and so on) are a different thing from the function names:

- they are written into the **Postgres checkpoints** of paused runs, so a run paused before a rename could not be resumed after it;
- they appear in **traces**, **API responses** and tests.

So the strings stay as they were even where the function name is now clearer (`"evidence"` is run by `gather_evidence`, `"analyst"` by `propose_action`). The convention test pins the full list; adding a node means adding its name there, and nobody edits an existing one.

## How the convention is enforced

`tests/agent_internals/test_agent_conventions.py` fails when:

- a graph node name changes (the persisted list is pinned);
- a node function is not async, not `snake_case`, or has no `@plain_node` / `@agent_node(...)` marker;
- a node does not live in `app/agent/nodes/` in a file named after it, or a node file holds more than one node;
- a marked function is in no graph;
- an agent name given to `@agent_node` is not a real role;
- names break PEP 8, or the same name or file name appears in both `agents/` and `nodes/`;
- a node file builds a graph (graphs are declared only in `graphs/`).

## Adding a node or an agent

- **A node:** create `nodes/<graph>/<function>.py` with one async function, mark it, add it to the graph's `NODES` and its edges in `graphs/<graph>.py`, add its graph name to `PERSISTED_NAMES` in the convention test.
- **An agent:** create `agents/<role>.py` with the prompt, the reply parser (fail closed when the reply cannot be read) and `run_<role>`; add the role to `AgentRole` in `agents/common.py` and re-export it in `agents/__init__.py`. Then call it from a node marked `@agent_node("<role>")`.

## Do our agents decide, or only call a model?

Mostly they call a model once and parse the reply; the order of steps is decided by code. That is a **workflow with model steps**. A smaller part really decides:

| Piece | Does it decide? | What it decides | What limits it (code) |
| --- | --- | --- | --- |
| Analyst (`agents/analyst.py`) | No: writes a proposal | The recommended action and its rationale | The Reviewer, and a code rule that citations must exist |
| Reviewer (`agents/reviewer.py`) | **Yes, a verdict** | approve, or revise (sends the Analyst back) | At most `max_revisions` loops; an unreadable reply counts as revise |
| Task Drafter (`agents/task_drafter.py`) | No: writes text | The follow-up note | Output guard; nothing is written before the user confirms |
| Supervisor (`agents/supervisor.py`) | **Yes, a choice** | Which specialist works next, and the researcher's search words | Only specialists on the allowed list; a bad answer falls back to the fixed pipeline's next step; turn limit |
| Answerer (`agents/answerer.py`) | No: writes text | The answer to a plain question | An answer citing no real evidence label is replaced by "could not find" |
| Knowledge agent (`agents/knowledge.py`) | **Yes, a loop** | Which knowledge base to search, how often, when to stop and answer | At most 4 tool turns and 4 calls per reply, then one forced plain answer |
| Prebuilt agent (`frameworks/langchain_agent.py`, optional) | **Yes, a loop** | Which evidence tools to call and when to stop | Step budget, timeout, recursion limit |

Also deterministic and not an agent: choosing the team (`mode_of`), the approval gate and the write. See [agent-boundaries.md](agent-boundaries.md) for what an agent may never do.

## Not verified

- Behaviour is checked by the existing suites and a before/after dump of every graph's nodes and edges (identical); nothing was run against a real model key.
- The Java edition has its own layout and was not changed.
