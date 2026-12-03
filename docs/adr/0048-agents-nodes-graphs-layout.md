# ADR 0048: Agents, nodes and graphs get their own packages, PEP 8 names and a convention test

- **Status:** Accepted
- **Date:** 2026-12-03
- **Roadmap sub-stage:** structure only, no behaviour change ([guide](../agents-and-nodes.md))

## Context

Reading the LangGraph code, three things looked the same: `agents.py` held three agents, their prompts and parsers in one file; `workflow.py` held the state, nine nodes, the edges, the run and the resume; `supervisor.py` and `routes/multi_chat.py` did the same for their graphs. Nodes are plain async functions, and nothing about a function says it is a node. A reader could not tell where an agent lived, which functions were nodes, or which "agents" decide anything.

## Decision

1. **One package per kind of thing:** `agents/` (one file per agent), `nodes/<graph>/` (one file per node), `graphs/` (one file per graph, with a `NODES` dict), `runs/` (entry points), `runtime/` (limits, trace, checkpointer, run context), plus `state.py`.
2. **PEP 8 names, no suffixes.** Modules and functions are `snake_case`, classes `CapWords`, constants `UPPER_SNAKE`. A thing is identified by its package, by a marker and by a test, not by a `_agent` or `_node` suffix. No function or file name is shared between `agents/` and `nodes/`.
3. **Markers.** `@plain_node` and `@agent_node("role")` only set attributes on the function and return it, so behaviour is unchanged.
4. **Graph node name strings are frozen.** The strings given to `graph.add_node(...)` are stored in Postgres checkpoints and appear in traces, API responses and tests, so they are not renamed even where the function is now named better (`"evidence"` is run by `gather_evidence`). The convention test pins the list.
5. **A convention test** (`tests/agent_internals/test_agent_conventions.py`) enforces the markers, the file-per-node rule, the persisted names, PEP 8 and the no-collision rule.
6. `frameworks/agent.py` is renamed `frameworks/langchain_agent.py`, so "agent" in a path no longer means two things.

## Consequences

- A reader can open `graphs/<graph>.py` for the shape, `nodes/<graph>/<function>.py` for a step and `agents/<role>.py` for a prompt.
- More, smaller files; imports are longer. Tests that patched module attributes now patch the module that uses the name (for example `nodes.account_review.draft.record_events`).
- Resuming a run paused before this change still works: the checkpointed node names are unchanged.
- The multi-source chat agents call the gateway directly, not the `LlmCall` seam, so they are not in `AgentRole`.
- The Java edition is unchanged; it is not part of this decision.
- Earlier ADRs and stage guides name the old files in their history; where they pointed to current code, the pointers were updated.
