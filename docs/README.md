# Customer Compass docs

Start here. The repo is the V3 learning project, seeded from `customer-compass-v2` (tag `v2-final`). Documents are grouped by what you want to do.

## Plan and decisions

| Document | What it is |
| --- | --- |
| [roadmap.md](roadmap.md) | The V3 plan: stages 0–9, sub-stages, tasks and exit criteria. Status of each stage is tracked here. |
| [recommendations-2.md](recommendations-2.md) | Implementation reference: findings on the V2 docs and code (D, R IDs), the tooling table (T1–T18), diagrams and risks. Frozen snapshot. |
| [adr/](adr/README.md) | One short decision record per tool or design choice, with pinned versions. |

## Learn the concepts

| Document | What it is |
| --- | --- |
| [stages/](stages/README.md) | **One guide per stage**, written when the stage is built: plain-language explanations, diagrams, worked examples from this project's data, glossary and self-check questions. Start with [Stage 0](stages/00-foundation.md). |
| [ai-terms.md](ai-terms.md) | **The AI colour code.** Every AI term in the docs is marked with a coloured square (🟪 concept, 🟦 tool, 🟩 data store or service, 🟧 model) and listed here A to Z in plain words, so the AI parts stand out from the ordinary software around them. |
| [concepts/](concepts/README.md) | Study companion assembled at the end (Stage 9): concept map, glossary, questions and answers, reading paths. One note is written so far: [RAG variants](concepts/rag-variants.md). |

## Understand the system


| Document | What it is |
| --- | --- |
| [architecture.md](architecture.md) | How the pieces fit together, request flow, and the stage-by-stage build-up. |
| [tech-stack.md](tech-stack.md) | **Single source of truth** for the technology in use, what each replaced, and free alternatives. |
| [api-reference.md](api-reference.md) | Every HTTP endpoint, request and response shape, error shape. |
| [agent-boundaries.md](agent-boundaries.md) | Which pattern to use for which question (SQL, RAG, tool calling, workflow, agents). |
| [agents-and-nodes.md](agents-and-nodes.md) | Where the agents, nodes and graphs live under `app/agent/`, how to tell them apart, the naming rules, and which of our agents really decide. |
| [agent-models.md](agent-models.md) | Which kind of model each agent and model call needs, and a checklist for new agents. |
| [agent-tool-calling-guide.md](agent-tool-calling-guide.md) | **Tool calling for this app's APIs, both ends.** How to add a tool to the app's own copilot, and how a separate agent can use a few of the app's APIs safely: what to do in the app, what to do in the agent, a worked example with real endpoints, a checklist and what can go wrong. |
| [port-status.md](port-status.md) | The Java sibling repo, the planned claims project, and how far the Java edition has caught up. |
| [fe/](fe/fe-architecture-overview.md) | Frontend layering and the chat request lifecycle. |

## Run and test

| Document | What it is |
| --- | --- |
| [testing-guide.md](testing-guide.md) | Commands to start everything, URLs to open, chat modes and sample questions, curl checks. |
| [acceptance-runbook.md](acceptance-runbook.md) | One linear walk through every Stage 0 to 4 PR: start, questions to type, expected results, stop or undo. |
| [smoke-test.md](smoke-test.md) | The quick path (about 30 minutes): the same checks as the runbook, short, with the re-ingest step after every wipe. |
| [hand-test-script.md](hand-test-script.md) | One page, about 20 minutes with keys: the same three questions on the application and on every comparison-lab backend, what to look for, and what the small sample data can and cannot prove. |
| [code-walkthrough-langgraph-langchain.md](code-walkthrough-langgraph-langchain.md) | The code level of the Python app: what the account follow-up agent does, LangGraph and LangChain terms, the graphs step by step with file and line, pause and resume, and an interview cheat sheet. |
| [troubleshooting.md](troubleshooting.md) | Known local-startup issues and how to use the chat panel. |
| [../evals/README.md](../evals/README.md) | The promptfoo evaluation suites. |

## Learning record (V2 baseline)

[v2-baseline/](v2-baseline/README.md) holds the frozen Stage 1–10 documents: how each part was hand-built in V2, with the goal, scope, acceptance criteria and honest limits. They are the "before" that V3 stages compare against. For the code level (what `MCPServer`, an agent module or a tool loop actually do), read the [V2 code walkthrough](v2-baseline/code-walkthrough.md); for how the V3 Python app uses LangGraph and LangChain, read the [LangGraph and LangChain walkthrough](code-walkthrough-langgraph-langchain.md).

## Conventions

- Stack facts (versions, models, providers) live in [tech-stack.md](tech-stack.md) only; other documents link to it.
- Decisions live in [adr/](adr/README.md), not in stage prose.
- Use repo-relative paths in docs, never absolute paths from a local machine.
- Update the affected docs in the same PR that changes behaviour. A PR that adds a technology or concept also updates its [stage guide](stages/README.md) and the [tech-stack](tech-stack.md) tables.
- The synthetic CRM data in this repo is original and does not reproduce any existing CRM product.
