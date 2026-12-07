# Developer commands. Install just once: `uv tool install rust-just` (or your package manager).
# Run `just` to list them.

set shell := ["bash", "-euo", "pipefail", "-c"]

api := "apps/api-py"

# list the recipes
default:
    @just --list

# start the core stack (db, vector store, api); chat needs OPENROUTER_API_KEY in .env
up:
    docker compose up -d db qdrant api-py

# also start the Java MCP server (Spring Boot, port 8003); the web app's radio buttons can then choose it
up-java:
    docker compose --profile java up -d --build mcp-spring

# build and test the Java MCP server (needs Java 21 and Maven)
java-test:
    cd services/mcp-java && mvn -B -ntp verify

# stop the stack (data volumes are kept)
down:
    docker compose down

# start only Postgres and wait until it is healthy (what the API tests need)
db:
    docker compose up -d --wait db

# lint, format check and type check, Python then web
lint:
    cd {{api}} && uv run ruff check .
    cd {{api}} && uv run ruff format --check .
    cd {{api}} && uv run mypy
    npm run lint
    npm run typecheck

# apply auto-fixes and formatting
fmt:
    cd {{api}} && uv run ruff check --fix .
    cd {{api}} && uv run ruff format .

# all tests
test: test-api test-web

# apply database migrations to the local Postgres (DATABASE_URL overrides the target)
migrate:
    cd {{api}} && uv run alembic upgrade head

# API tests with coverage (needs Postgres, started and migrated for you)
test-api: db migrate
    cd {{api}} && uv run pytest -q --cov --cov-report=term-missing:skip-covered

# only the API-contract tests: they must pass unchanged through the LangGraph port (see apps/api-py/tests/README.md)
test-contract: db migrate
    cd {{api}} && uv run pytest -q -m contract

# everything except the contract tests (the ones that may change with the code behind the API)
test-internal: db migrate
    cd {{api}} && uv run pytest -q -m "not contract"

# web tests
test-web:
    npm test

# production build of the web app
build:
    npm run build

# load the sample documents into the vector store (stack must be up)
seed:
    curl -fsS -X POST http://localhost:8001/api/v1/documents/ingest

# reproduce the saved baseline (evals/baseline/v2.json); stack must be up and seeded, see evals/README.md
eval:
    uv run --project {{api}} python evals/run_eval.py --check evals/baseline/v2.json

# measure all suites and overwrite the saved baseline (do this only on purpose)
eval-baseline:
    uv run --project {{api}} python evals/run_eval.py --out evals/baseline/v2.json

# only the retrieval suite against the saved baseline (stack up, documents ingested, GOOGLE_API_KEY)
eval-retrieval:
    uv run --project {{api}} python evals/run_eval.py --suites retrieval --check evals/baseline/v2.json

# the same, with hybrid search on (Stage 4.1): needs `just up` and a fresh ingest first
eval-hybrid:
    RETRIEVAL_MODE=hybrid uv run --project {{api}} python evals/run_eval.py --suites retrieval --check evals/baseline/v2.json

# hybrid search plus the hosted reranker (Stage 4.1b): needs RERANK_PROVIDER, its key, and a fresh ingest
eval-rerank:
    RETRIEVAL_MODE=hybrid RERANK_PROVIDER=${RERANK_PROVIDER:-voyage} uv run --project {{api}} python evals/run_eval.py --suites retrieval --check evals/baseline/v2.json

# Stage 5.2: LLM-judged answer quality, replayed from the recorded judge answers (offline, free, no keys).
# Prints one metrics table for this branch next to baseline/judged-v1.json; DeepEval is layered on, not installed by default.
eval-judged:
    uv run --project {{api}} --with-requirements evals/requirements-judge.txt python evals/run_judged.py --check

# record judge answers that are missing from the cache (needs OPENROUTER_API_KEY; new answers need the API running, API_URL=http://localhost:8001)
eval-judged-record:
    uv run --project {{api}} --with-requirements evals/requirements-judge.txt python evals/run_judged.py --mode record --check

# Stage 5.3: the guard comparison table (our rules, our classifier, Llama Guard, NeMo Guardrails, Presidio), replayed from the recorded verdicts (offline, free, no keys)
eval-guards:
    uv run --project {{api}} python evals/compare_guards.py --check

# record verdicts missing from the cache (needs OPENROUTER_API_KEY; the paid models cost a few cents in all); NeMo Guardrails and Presidio are layered on, not installed by default
eval-guards-record:
    uv run --project {{api}} --with-requirements evals/requirements-guards.txt python evals/compare_guards.py --mode record --check

# Stage 5.4: agentic retrieval against plain hybrid search (42 questions, one before/after table), replayed from the recorded searches and model calls (offline, free, no keys)
eval-agentic:
    uv run --project {{api}} python evals/compare_agentic.py --check

# record what is missing from agentic/cache.jsonl and agentic/snapshots.json (needs the stack with documents ingested, GOOGLE_API_KEY and OPENROUTER_API_KEY; the paid model costs a few cents in all)
eval-agentic-record:
    RETRIEVAL_MODE=hybrid uv run --project {{api}} python evals/compare_agentic.py --mode record --check

# Stage 5.5: manual versus framework, one table per seam (chunker, retrieval, agent), replayed from the recorded measurements (offline, free, no keys)
eval-frameworks:
    uv run --project {{api}} python evals/compare_frameworks.py --check

# measure again: needs Postgres with the demo data, Qdrant with documents ingested under RETRIEVAL_IMPL=frameworks (so chunks carry LangChain's nested metadata), GOOGLE_API_KEY and OPENROUTER_API_KEY; the paid model costs a few cents in all
eval-frameworks-record:
    uv run --project {{api}} --with-requirements evals/requirements-frameworks.txt python evals/compare_frameworks.py --mode record --check

# E1.3: the three multi-source strategies on 24 labelled questions, replayed from the recorded answers (offline, free, no keys)
eval-multi:
    python3 evals/knowledge-bases/compare_strategies.py

# E1.3: replay and fail if the counts differ from evals/knowledge-bases/baseline.json
eval-multi-check:
    python3 evals/knowledge-bases/compare_strategies.py --check

# E1.3: ask the running API (the CRM documents and agri-supply ingested, GOOGLE_API_KEY and OPENROUTER_API_KEY set) for what is not recorded yet; API_URL, MODEL and EMBEDDING_MODEL are optional (the paid model costs a fraction of a cent)
eval-multi-record:
    python3 evals/knowledge-bases/compare_strategies.py --record

# E7: start Neo4j for Graph RAG (the `graph` compose profile; not part of `just up`)
up-graph:
    docker compose --profile graph up -d --wait neo4j

# E7: read the sample documents into the Neo4j graph (needs Neo4j up, OPENROUTER_API_KEY in your shell and the optional packages; replaces the graph, so re-running never duplicates)
graph-ingest:
    cd {{api}} && uv run --with-requirements ../../evals/requirements-graph-rag.txt python -m app.graphrag.ingest

# E7: run the API on this machine with the Graph RAG packages and GRAPH_RAG=on (the API image does not ship them; stop the api-py container first: `docker compose stop api-py`)
api-graph:
    cd {{api}} && GRAPH_RAG=on uv run --with-requirements ../../evals/requirements-graph-rag.txt uvicorn app.main:app --host 127.0.0.1 --port 8001

# E7: the Graph RAG tests that need the optional packages (a fake model and a fake graph; no Neo4j, no key)
test-graph-rag: db migrate
    cd {{api}} && uv run --with-requirements ../../evals/requirements-graph-rag.txt python -m pytest -q -m graph_rag

# E7: the same, plus the test that runs against a real Neo4j: it starts a scratch container on port 27687 and removes it afterwards
test-graph-neo4j: db migrate
    #!/usr/bin/env bash
    set -euo pipefail
    docker run -d --rm --name cc-graph-test-neo4j -p 127.0.0.1:27687:7687 -e NEO4J_AUTH=neo4j/graph_test_password -e 'NEO4J_PLUGINS=["apoc"]' neo4j:5.26.34-community >/dev/null
    trap 'docker stop cc-graph-test-neo4j >/dev/null' EXIT
    until docker exec cc-graph-test-neo4j cypher-shell -u neo4j -p graph_test_password 'RETURN apoc.version()' >/dev/null 2>&1; do sleep 3; done
    cd {{api}} && GRAPH_TEST_NEO4J_URI=bolt://localhost:27687 GRAPH_TEST_NEO4J_PASSWORD=graph_test_password uv run --with-requirements ../../evals/requirements-graph-rag.txt python -m pytest -q -m graph_rag

# E8: caption the sample images with a vision model and store the captions in Qdrant (needs Qdrant up, OPENROUTER_API_KEY and GOOGLE_API_KEY in your shell and the optional package; replaces the image index, so re-running never duplicates)
image-ingest:
    cd {{api}} && uv run --with-requirements ../../evals/requirements-multimodal-rag.txt python -m app.multimodal.ingest

# E8: run the API on this machine with the Multimodal RAG package and MULTIMODAL_RAG=on (the API image does not ship it; stop the api-py container first: `docker compose stop api-py`)
api-images:
    cd {{api}} && MULTIMODAL_RAG=on uv run --with-requirements ../../evals/requirements-multimodal-rag.txt uvicorn app.main:app --host 127.0.0.1 --port 8001

# E8: the Multimodal RAG tests that need the optional package (a scripted vision model and recorded Qdrant calls; no key, no network)
test-multimodal-rag: db migrate
    cd {{api}} && uv run --with-requirements ../../evals/requirements-multimodal-rag.txt python -m pytest -q -m multimodal_rag

# Stage 5.5: the framework side's own tests plus the whole API-contract suite run against AGENT_IMPL=frameworks (the framework packages are layered on; the default install never needs them)
test-frameworks: db migrate
    cd {{api}} && uv run --with-requirements ../../evals/requirements-frameworks.txt pytest -q -m frameworks
    cd {{api}} && AGENT_IMPL=frameworks uv run --with-requirements ../../evals/requirements-frameworks.txt pytest -q -m contract

# offline suite only: the rule-based guard against the adversarial prompts (no stack needed)
eval-offline:
    uv run --project {{api}} python evals/run_eval.py --suites adversarial

# time the agent workflow against the live API and suggest limits (needs the stack, seeded data and OPENROUTER_API_KEY); see docs/adr/0012-agent-limits.md
measure-limits runs="3":
    uv run --project {{api}} python evals/measure_limits.py --runs {{runs}} --out evals/baseline/limits.json

# check a running MCP tool server against contracts/mcp-tools.json, e.g. `just mcp-contract http://localhost:8002/mcp`
mcp-contract url:
    uv run --project {{api}} python contracts/check_server.py {{url}}

# call one tool on a running MCP server, e.g. `just mcp-call http://localhost:8003/mcp get_open_deals '{"company_name": "Acme"}'` (no tool name: list the tools)
mcp-call url tool='' args='{}':
    uv run --project {{api}} python contracts/call_tool.py "{{url}}" "{{tool}}" '{{args}}'

# list what an MCP server offers (tools, resources, prompts); optionally read a resource: `just mcp-capabilities http://localhost:8002/mcp crm://companies` (E6)
mcp-capabilities url uri='':
    uv run --project {{api}} python contracts/list_capabilities.py "{{url}}" {{uri}}

# regenerate the MCP tools from the API's OpenAPI document and the allowlist in apps/api-py/mcp_openapi_policy.yaml (E6, ADR 0046)
mcp-generate:
    cd {{api}} && uv run python -m app.mcp.openapi_gen

# fail if the generated MCP tools are out of date (the API tests run the same check)
mcp-generate-check:
    cd {{api}} && uv run python -m app.mcp.openapi_gen --check

# run the second MCP server, whose tools are generated; needs the API up (MCP_OPENAPI_API_URL, default http://127.0.0.1:8000), port 8004 (E6)
mcp-openapi-server:
    cd {{api}} && uv run python -m app.mcp.openapi_server

# on a PR branch: report (or with --apply, resolve) merge conflicts that need no decision; see docs/adr/0013-conflict-bot.md
resolve-conflicts *args:
    python3 scripts/resolve_conflicts.py {{args}}

# the older promptfoo suite (needs the stack and OPENROUTER_API_KEY for the judge model); see evals/README.md
eval-promptfoo:
    cd evals && npx promptfoo@latest eval -c promptfooconfig.yaml

# the knowledge bases and their chunk counts (Python extension E1). Example: just kb-list
kb-list:
    @curl -s localhost:8001/api/v1/knowledge-bases | python3 -m json.tool

# (re)build an extra knowledge base from its folder. Example: just kb-ingest agri-supply
kb-ingest id:
    @curl -s -X POST localhost:8001/api/v1/knowledge-bases/{{id}}/ingest | python3 -m json.tool

# search one knowledge base. Example: just kb-search agri-supply "re-entry interval after spraying"
kb-search id query:
    @python3 -c 'import json,sys,urllib.request as u; r=u.Request("http://localhost:8001/api/v1/knowledge-bases/"+sys.argv[1]+"/search", json.dumps({"query":sys.argv[2]}).encode(), {"Content-Type":"application/json"}); print(json.dumps(json.load(u.urlopen(r)), indent=2))' {{id}} "{{query}}"

# ask the supervisor (Python extension E3.1): it chooses the specialists turn by turn; MODEL=<id> picks the model, API_URL the address. Example: just supervise "Analyze Acme Fabrication and recommend a next action"
supervise message:
    @python3 -c 'import json,os,sys,urllib.error,urllib.request as u; p={"message":sys.argv[1]}; p.update({k:os.environ[v] for k,v in (("model","MODEL"),) if os.environ.get(v)}); r=u.Request(os.environ.get("API_URL","http://localhost:8001").rstrip("/")+"/api/v1/agent/supervise", json.dumps(p).encode(), {"Content-Type":"application/json"}); exec("try:\n  t=u.urlopen(r,timeout=180).read()\nexcept urllib.error.HTTPError as e:\n  t=e.read()"); print(json.dumps(json.loads(t), indent=2, ensure_ascii=False))' "{{message}}"

# ask across all knowledge bases (Python extension E1.2). STRATEGY=route|all|agent (default route), MODEL=<id> picks the model, API_URL the address. Example: STRATEGY=all just multi "How long must workers stay out after spraying?"
multi question:
    @python3 -c 'import json,os,sys,urllib.error,urllib.request as u; p={"messages":[{"role":"user","content":sys.argv[1]}]}; p.update({k:os.environ[v] for k,v in (("strategy","STRATEGY"),("model","MODEL")) if os.environ.get(v)}); r=u.Request(os.environ.get("API_URL","http://localhost:8001").rstrip("/")+"/api/v1/chat/multi", json.dumps(p).encode(), {"Content-Type":"application/json"}); exec("try:\n  t=u.urlopen(r,timeout=180).read()\nexcept urllib.error.HTTPError as e:\n  t=e.read()"); print(json.dumps(json.loads(t), indent=2, ensure_ascii=False))' "{{question}}"

# E3.3: the fixed pipeline against the supervisor on the ten golden agent cases, replayed from the recording (offline, free, no keys; says so when nothing is recorded yet)
eval-supervisor:
    python3 evals/supervisor/compare_agents.py

# E3.3: replay and fail if a count differs from evals/supervisor/baseline.json
eval-supervisor-check:
    python3 evals/supervisor/compare_agents.py --check

# E3.3: ask the running API (the stack up, the CRM documents and agri-supply ingested, GOOGLE_API_KEY and OPENROUTER_API_KEY set) for what is not recorded yet: 10 cases x 2 runs x 2 arms = 40 requests, about 14 to 20 minutes and a few hundred embedding calls; API_URL, MODEL and EMBEDDING_MODEL are optional
eval-supervisor-record:
    python3 evals/supervisor/compare_agents.py --record

# render docs/diagrams/*.mmd to docs/img/diagrams/*.png (needs Docker; the first run pulls a ~2.4 GB image)
diagrams:
    for f in docs/diagrams/*.mmd; do n=$(basename "$f" .mmd); docker run --rm --user "$(id -u):$(id -g)" -v "$PWD/docs":/data ghcr.io/mermaid-js/mermaid-cli/mermaid-cli:12.0.0 -p /data/diagrams/mermaid-puppeteer.json -i "/data/diagrams/$n.mmd" -o "/data/img/diagrams/$n.png" -s 2 -b white || exit 1; echo "rendered $n"; done

# apply the AI colour code to the docs and regenerate docs/ai-terms.md (edit docs/ai-terms.yaml first)
ai-terms:
    uv run --project {{api}} python scripts/ai_terms.py write

# fail if the docs or docs/ai-terms.md are out of date with docs/ai-terms.yaml (CI runs the same check)
ai-terms-check:
    uv run --project {{api}} python scripts/ai_terms.py check

# comparison lab (E5): lint and test every module; no keys, no network
comparisons-test:
    cd comparisons && uv run ruff check . && uv run ruff format --check . && uv run pytest -q

# E5.1 tool calling with LangChain (create_agent) on port 19101 (needs OPENROUTER_API_KEY and the application up)
comparisons-tool-calling-with-langchain:
    cd comparisons && PYTHONPATH=common:tool-calling/withLangChain uv run python tool-calling/withLangChain/main.py

# E5.1 tool calling with LangGraph (a StateGraph we draw) on port 19102 (same settings)
comparisons-tool-calling-with-langgraph:
    cd comparisons && PYTHONPATH=common:tool-calling/withLangGraph uv run python tool-calling/withLangGraph/main.py

# E5.2 RAG ingestion with LangChain on port 19111 (needs GOOGLE_API_KEY and `just qdrant`; replaces the collection compare_withlangchain)
comparisons-ingest-with-langchain:
    cd comparisons && PYTHONPATH=common:rag-ingestion/withLangChain uv run python rag-ingestion/withLangChain/main.py

# E5.3 RAG retrieval with LangChain on port 19121 (needs GOOGLE_API_KEY, `just qdrant` and a prior `just comparisons-ingest-with-langchain` run)
comparisons-retrieve-with-langchain:
    cd comparisons && PYTHONPATH=common:rag-retrieval/withLangChain uv run python rag-retrieval/withLangChain/main.py

# E5.4 observed tool calling with LangChain (callbacks) on port 19131 (TELEMETRY_ENABLED=true to record; needs OPENROUTER_API_KEY and the application up)
comparisons-observe-with-langchain:
    cd comparisons && PYTHONPATH=common:tool-calling/withLangChain:observability/withLangChain uv run python observability/withLangChain/main.py

# E5.4 observed tool calling with LangGraph (stream updates) on port 19132 (same settings)
comparisons-observe-with-langgraph:
    cd comparisons && PYTHONPATH=common:tool-calling/withLangGraph:observability/withLangGraph uv run python observability/withLangGraph/main.py

# E5.5 the agent with an approval pause as a LangGraph StateGraph on port 19141 (needs OPENROUTER_API_KEY and the application up)
comparisons-agent-with-langgraph:
    cd comparisons && PYTHONPATH=common:agent-graph/withLangGraph uv run python agent-graph/withLangGraph/main.py

# E5.5 the agent with an approval pause as a LangChain create_agent with human-approval middleware on port 19142 (same settings)
comparisons-agent-with-langchain:
    cd comparisons && PYTHONPATH=common:agent-graph/withLangChain uv run python agent-graph/withLangChain/main.py

# E5.6 conversation memory with LangChain (message history and trim_messages) on port 19162 (needs OPENROUTER_API_KEY; MEMORY_* settings change the limits)
comparisons-memory-with-langchain:
    cd comparisons && PYTHONPATH=common:memory/withLangChain uv run python memory/withLangChain/main.py

# E5.6 conversation memory with LangGraph (the checkpointer and a thread id) on port 19161 (same settings)
comparisons-memory-with-langgraph:
    cd comparisons && PYTHONPATH=common:memory/withLangGraph uv run python memory/withLangGraph/main.py

# E5.7 the supervisor pattern on LangGraph on port 19151 (needs OPENROUTER_API_KEY and the application up)
comparisons-multi-agent-supervisor:
    cd comparisons && PYTHONPATH=common:multi-agent/supervisor/withLangGraph uv run python multi-agent/supervisor/withLangGraph/main.py

# E5.7 the hierarchical pattern (a top supervisor over two child graphs) on port 19152 (same settings)
comparisons-multi-agent-hierarchical:
    cd comparisons && PYTHONPATH=common:multi-agent/hierarchical/withLangGraph uv run python multi-agent/hierarchical/withLangGraph/main.py

# E5.7 the network pattern (peers name each other) on port 19153 (same settings)
comparisons-multi-agent-network:
    cd comparisons && PYTHONPATH=common:multi-agent/network/withLangGraph uv run python multi-agent/network/withLangGraph/main.py

# E5.7 the handoff pattern (agents hand the work on by name) on port 19154 (same settings)
comparisons-multi-agent-handoff:
    cd comparisons && PYTHONPATH=common:multi-agent/handoff/withLangGraph uv run python multi-agent/handoff/withLangGraph/main.py
