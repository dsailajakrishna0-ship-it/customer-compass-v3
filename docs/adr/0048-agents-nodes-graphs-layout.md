# ADR 0048: Agents, nodes and graphs get their own packages, role-suffixed names and a convention test

- **Status:** Accepted (amended the same day: the owner chose role suffixes, see "Amendment")
- **Date:** 2026-12-03
- **Roadmap sub-stage:** structure only, no behaviour change ([guide](../agents-and-nodes.md))

## Context

Reading the LangGraph code, three things looked the same: `agents.py` held three agents, their prompts and parsers in one file; `workflow.py` held the state, nine nodes, the edges, the run and the resume; `supervisor.py` and `routes/multi_chat.py` did the same for their graphs. Nodes are plain async functions, and nothing about a function says it is a node. A reader could not tell where an agent lived, which functions were nodes, or which "agents" decide anything. While debugging a flow such as `analyst -> analyst` it was not possible to tell from a name whether it was a node, an agent or something else.

## Decision

1. **One package per kind of thing.** `agents/` (one file per agent) and `runtime/` (limits, trace, checkpointer, run context, node info) are siblings of `workflow/`, which holds everything that is a LangGraph workflow: `workflow/graphs/` (one file per graph, with a `NODES` dict), `workflow/nodes/<graph>/` (one file per node), `workflow/runs/` (entry points) and `workflow/state.py`.
2. **PEP 8 names with a role suffix.** Agents `<role>_agent.py` with `run_<role>_agent`; nodes `<verb>_node.py` with the function `<verb>_node`; graphs `<name>_graph.py` with `build_<name>_graph`; runs `<name>_run.py`. No name has two kinds, and where an agent and a node could be mixed up they also use different words (`propose_action_node` runs `analyze_node` runs `run_analyst_agent`).
3. **Markers.** `@plain_node` and `@agent_node("role")` set `node_kind` and `node_agents` on the function. The wrapper they return calls the function unchanged and adds only logging and span attributes (decision 5).
4. **Graph node name strings are frozen.** The strings given to `graph.add_node(...)` (`"analyst"`, `"human_approval"`, ...) are stored in Postgres checkpoints and appear in traces, API responses and tests, so they are not renamed even where the function is now named better. The convention test pins the list.
5. **Debugging attributes, additive and out of the API.** Each node run writes one log line from the logger `app.agent.node` (`node_function`, `node_kind`, `agent_role`, `graph_node`, `status`, `duration_ms`), and the step spans carry `agent.node.function`, `agent.node.kind`, `agent.node.agent_role` and `agent.node.graph_name`. `TraceStep` and the API response are unchanged.
6. **A convention test** (`tests/agent_internals/test_agent_conventions.py`) enforces the markers, the suffixes, the file-per-node rule, the persisted names, PEP 8 and the one-kind-per-name rule.
7. `frameworks/agent.py` is renamed `frameworks/langchain_agent.py`, so "agent" in a path no longer means two things.

## Consequences

- A reader can open `workflow/graphs/<name>_graph.py` for the shape, `workflow/nodes/<graph>/<verb>_node.py` for a step and `agents/<role>_agent.py` for a prompt, and a name says which kind it is.
- Longer names and more, smaller files. Tests that patched module attributes now patch the module that uses the name (for example `workflow.nodes.account_review.draft_node.record_events`).
- Resuming a run paused before this change still works: the checkpointed node names are unchanged.
- One INFO log line per node run (about nine per account review).
- The multi-source chat agents call the gateway directly, not the `LlmCall` seam, so they are not in `AgentRole`.
- The Java edition is unchanged; a matching convention is a roadmap follow-up.
- Earlier ADRs and stage guides name the old files in their history; where they pointed to current code, the pointers were updated.

## Amendment: why the suffixes (owner decision)

The first version of this change used plain PEP 8 names with no suffixes and relied on the package, the marker and the test to say what a thing is. The owner reversed that: while debugging a flow like `analyst -> analyst` he cannot tell, from a name in a log or a stack trace, whether it is a node, an agent or something else, and a path is not always in front of him. A suffix travels with the name. The persisted graph node names could not take the suffix, so the same information was added to logs and spans instead (decision 5). The suffixes still follow PEP 8: they are ordinary snake_case words.
