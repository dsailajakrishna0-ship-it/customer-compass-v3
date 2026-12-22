# AI terms, A to Z

> Generated from [`ai-terms.yaml`](ai-terms.yaml) by `just ai-terms`. Do not edit by hand.

Building with language models brings a lot of new words, mixed in with ordinary software words. This project marks the AI ones with a coloured square the first time they appear in each section of the main docs, so you can tell "this is the AI part" from "this is normal engineering" at a glance.

| Marker | Meaning | Examples |
| --- | --- | --- |
| 🟪 | **AI concept or technique**. An idea or method used when building with language models. | LLM, Prompt, System prompt, Prompt injection, Jailbreak, Guardrails, ... |
| 🟦 | **AI framework, library or tool**. Software you install or call to build, run or check AI features. | LangGraph, LangChain, LLMGraphTransformer, Cypher, LlamaIndex, ... |
| 🟩 | **AI data store or service**. A database or hosted service that holds or serves AI data and models. | Qdrant, Neo4j, pgvector, OpenRouter, Ollama, Google AI Studio, ... |
| 🟧 | **AI model**. A trained model that generates text, makes embeddings or classifies input. | Qwen, gemini-embedding-001, Gemini, Gemma, Llama Guard, LFM, Nemotron, ... |

Anything **without** a marker is ordinary software (databases, web frameworks, build and delivery tools). Those are listed at the end of this page.

## 🟪 AI concept or techniques

An idea or method used when building with language models.

| Term | In plain words | Matters from | Read more |
| --- | --- | --- | --- |
| 🟪 **Agent** | A program where a model chooses which steps or tools to use to reach a goal, in a loop with hard limits. | V2 seed | [V2 record](v2-baseline/part-4-autonomy-protocols/10-agentic-assistant.md) |
| 🟪 **Agentic retrieval** | A search that checks its own results and acts on what it finds: it asks whether the passages help, tries a better query if not, and checks the answer against the sources. | sub-stage 5.4 |  |
| 🟪 **Bind tools** | Telling a chat model which tools it may call. | sub-stage 5.5 | [guide](code-walkthrough-langgraph-langchain.md) |
| 🟪 **BM25** | A classic keyword-scoring method for search, the keyword half of hybrid search. | sub-stage 4.1 |  |
| 🟪 **Chat model** | The shape LangChain expects from a model; an adapter lets our own gateway fill that shape. | sub-stage 5.5 | [guide](code-walkthrough-langgraph-langchain.md) |
| 🟪 **Checkpointer** | Saves an agent's state so a paused run can resume later, even after a restart. | sub-stage 3.2 |  |
| 🟪 **Chunking** | Cutting documents into small pieces so each piece can be embedded and retrieved on its own. | V2 seed | [V2 record](v2-baseline/part-1-foundations/03-basic-rag.md) |
| 🟪 **Community summaries** | In the Microsoft-style Graph RAG, clusters of related things in the graph are summarised in advance by a model, and broad questions are answered from those summaries. | E8 | [guide](concepts/rag-variants.md) |
| 🟪 **Conditional edge** | A graph arrow whose target is chosen by a small function that reads the state, such as 'approved: go to draft, otherwise go back to analyze'. | sub-stage 3.2 | [guide](code-walkthrough-langgraph-langchain.md) |
| 🟪 **Contextual retrieval** | At ingest a model writes one line of context for each chunk (which document and topic it came from), and that line is embedded with the chunk so the chunk is not orphaned. | E8 | [guide](concepts/rag-variants.md) |
| 🟪 **Corrective RAG** | A RAG variant that grades the retrieved passages and, when they are weak, rewrites the query and searches again instead of answering from poor evidence. | sub-stage 5.4 |  |
| 🟪 **Cosine similarity** | A score for how closely two embeddings point in the same direction; higher means more similar in meaning. | V2 seed | [V2 record](v2-baseline/part-1-foundations/03-basic-rag.md) |
| 🟪 **Embedding** | A list of numbers that captures the meaning of a text, so texts with similar meaning get similar numbers. | V2 seed | [V2 record](v2-baseline/part-1-foundations/03-basic-rag.md) |
| 🟪 **Entity and relation extraction** | Having a model read text and list the things in it (people, companies, products) and how they relate, in a fixed format a program can store. | E7 |  |
| 🟪 **Evals** | Repeatable tests for an AI system: fixed questions with known right answers, scored by code or by a judge model. | sub-stage 0.7 | [stage guide](stages/00-foundation.md) |
| 🟪 **Golden set** | The fixed test questions, each with a known right answer, used to measure the system. | sub-stage 0.7 | [stage guide](stages/00-foundation.md) |
| 🟪 **Graph RAG** | A RAG variant that also keeps the relations between things (who works at which company, which issue affects which product) as a graph, and adds the relations around the best chunks to the answer's sources. It helps with questions that connect facts spread over several documents. | E7 |  |
| 🟪 **Grounding check** | A model lists the claims in an answer that none of the sources support, so an answer that invents a number or name can be flagged. | sub-stage 5.4 |  |
| 🟪 **Guardrails** | Checks around a model that block unsafe input or unsafe output. Ours start as simple rules. | V2 seed | [V2 record](v2-baseline/part-3-trust-safety/08-prompt-injection-guardrails.md) |
| 🟪 **Hallucination** | A confident answer that the facts or documents do not support. | V2 seed |  |
| 🟪 **HNSW** | An index that makes nearest-neighbour search fast on large collections by giving up a little exactness. | V2 seed |  |
| 🟪 **Human in the loop** | A person must approve a risky step, such as creating a task, before it happens. | V2 seed | [V2 record](v2-baseline/part-4-autonomy-protocols/10-agentic-assistant.md) |
| 🟪 **Hybrid search** | Combining meaning-based search (embeddings) with keyword search, which often finds more of the right documents than either alone. | sub-stage 4.1 |  |
| 🟪 **HyDE** | Hypothetical document embeddings: a model writes a made-up answer to the question, and that text (which looks like the stored chunks) is embedded and searched instead of the question. | E8 | [guide](concepts/rag-variants.md) |
| 🟪 **Image caption** | A text description of a picture, written by a vision model. It is what gets chunked, embedded and searched, because the search index holds text and vectors, not pixels. | E8 |  |
| 🟪 **Inference** | Running a trained model to get an answer, as opposed to training it. | V2 seed |  |
| 🟪 **Jailbreak** | A prompt written to push a model past its safety rules. | V2 seed | [V2 record](v2-baseline/part-3-trust-safety/08-prompt-injection-guardrails.md) |
| 🟪 **Knowledge base** | A named collection of documents that is indexed and searched on its own. A system can hold several (for example the CRM's documents and another business's handbook) and choose where to look. | E1.1 |  |
| 🟪 **Knowledge graph** | A store of facts as things (nodes) joined by named relations (edges), such as Maya Chen -WORKS_AT-> Acme Fabrication. | E7 |  |
| 🟪 **LLM** | Large language model: a program trained on huge amounts of text that predicts likely next words, which lets it answer questions and write text. | V2 seed | [V2 record](v2-baseline/part-1-foundations/02-first-llm-chat.md) |
| 🟪 **LLM as judge** | Using a second model to grade another model's answers when code cannot score them. | V2 seed |  |
| 🟪 **LLM gateway** | One front door for calling many model providers the same way, with fallback and retries. | sub-stage 1.2 |  |
| 🟪 **Long context** | Putting a whole corpus into one very large prompt instead of retrieving pieces. Simple, but cost and delay grow with the prompt on every question. | E8 | [guide](concepts/rag-variants.md) |
| 🟪 **MCP adapters** | A LangChain package that connects to an MCP server and turns its tools, resources and prompts into LangChain objects (client side only). | E6 | [guide](code-walkthrough-langgraph-langchain.md) |
| 🟪 **MRR** | Mean reciprocal rank: how high the first correct result sits (rank 1 scores 1, rank 2 scores 0.5), averaged over all questions. | sub-stage 0.7 | [stage guide](stages/00-foundation.md) |
| 🟪 **Multi-query retrieval** | A model writes several versions of the question, each is searched, and the result lists are merged by rank. | E8 | [guide](concepts/rag-variants.md) |
| 🟪 **Multi-source RAG** | RAG over more than one knowledge base, with a decision about which to search (a router, all of them, or the model's own choice) and a way to merge the results. | E1.1 |  |
| 🟪 **Multimodal RAG** | A RAG variant whose sources are not only text but also pictures (charts, diagrams, screenshots, scanned pages). Here a vision model describes each picture once, the description is searched like any chunk, and the best pictures are looked at again with the question. | E8 |  |
| 🟪 **Open-weights model** | A model whose trained numbers are published, so you can run it yourself. | V2 seed |  |
| 🟪 **OpenAI-compatible API** | An API shaped like OpenAI's chat API, which many providers copy, so one client can talk to all of them. | V2 seed |  |
| 🟪 **Parent-document retrieval** | Search small chunks (they match well) but give the model the larger section each one came from (it reads well). | E8 | [guide](concepts/rag-variants.md) |
| 🟪 **PII** | Personally identifiable information: data that identifies a person, such as a name or email address. | sub-stage 5.3 |  |
| 🟪 **Prebuilt agent** | A ready-made agent loop from a framework: the model chooses which tools to call, the framework runs them and loops until the model answers without a tool call. | sub-stage 5.5 |  |
| 🟪 **Prompt** | The text sent to a model: instructions plus the question. What you put in it strongly shapes the answer. | V2 seed | [V2 record](v2-baseline/part-1-foundations/02-first-llm-chat.md) |
| 🟪 **Prompt injection** | Text that tries to trick a model into ignoring its rules, for example an instruction hidden in a document or a message. | V2 seed | [V2 record](v2-baseline/part-3-trust-safety/08-prompt-injection-guardrails.md) |
| 🟪 **Query rewrite** | Having a model rephrase a search query (use the right names and terms, drop filler) so a second search can find what the first one missed. | sub-stage 5.4 |  |
| 🟪 **Query routing** | Deciding which knowledge base (or tool) can answer a question before searching. A router can be a rule, a model that reads descriptions, or the answering model itself choosing a tool. | E1.2 |  |
| 🟪 **RAG** | Retrieval-augmented generation: fetch relevant documents first and give them to the model, so its answer is based on your data and can cite sources. | V2 seed | [V2 record](v2-baseline/part-1-foundations/03-basic-rag.md) |
| 🟪 **recall@k** | Of the documents that should come back, the share found in the first k results. | sub-stage 0.7 | [stage guide](stages/00-foundation.md) |
| 🟪 **Reciprocal rank fusion (RRF)** | A way to merge several best-first result lists into one using only each item's position, so scores from different searches never have to be compared. | sub-stage 4.1 |  |
| 🟪 **Recursion limit** | A hard cap on how many steps a graph run may take, a backstop against endless loops. | sub-stage 3.2 | [guide](code-walkthrough-langgraph-langchain.md) |
| 🟪 **Relevance check** | A model reads the question and each retrieved passage and says which passages actually help answer it; the rest are dropped. | sub-stage 5.4 |  |
| 🟪 **Reranker** | A second, more careful model that re-orders the first search results so the best ones come first. | sub-stage 4.1 |  |
| 🟪 **Retrieval** | Finding the pieces of text most relevant to a question before the model answers. | V2 seed | [V2 record](v2-baseline/part-2-grounded-intelligence/05-realistic-crm-rag.md) |
| 🟪 **Self-RAG** | A RAG method where the model is trained to decide when to retrieve and to critique its own retrieved passages and answer while it writes. | E8 | [guide](concepts/rag-variants.md) |
| 🟪 **Sparse vector** | A vector with one number per word, mostly zeros: it records which words a text contains, for keyword search. The opposite of a dense embedding. | sub-stage 4.1 |  |
| 🟪 **State graph** | An agent's steps drawn as boxes (nodes) and arrows (edges) around one shared record (the state); the framework runs it and saves the state. | sub-stage 3.2 | [guide](code-walkthrough-langgraph-langchain.md) |
| 🟪 **Streaming** | Sending the model's answer word by word as it is produced, instead of waiting for the whole answer. Usually done with Server-Sent Events (SSE). | sub-stage 1.4 |  |
| 🟪 **Structured output** | Making the model answer in a fixed shape (JSON that matches a schema) instead of free text, so code can use it safely. | sub-stage 2.1 |  |
| 🟪 **System prompt** | Hidden instructions that set the model's role and rules before the user's message. | V2 seed | [V2 record](v2-baseline/part-3-trust-safety/08-prompt-injection-guardrails.md) |
| 🟪 **Text splitter** | A tool that cuts a long text into chunks, preferring to cut at paragraph, line and word edges instead of at a fixed character count. | sub-stage 5.5 |  |
| 🟪 **Text-to-SQL** | A model writes a database query from a question and the query is run. Powerful for counts and totals, but a model-written query can be steered, so it should be read-only. | E8 | [guide](concepts/rag-variants.md) |
| 🟪 **Thread id** | The key a saved agent run is stored under, so the same id finds the same paused run. | sub-stage 3.2 | [guide](code-walkthrough-langgraph-langchain.md) |
| 🟪 **Tool calling** | The model asks the app to run a function, for example looking up a company, then uses the result in its answer. | V2 seed | [V2 record](v2-baseline/part-4-autonomy-protocols/09-tool-calling-mcp.md) |
| 🟪 **Tool node** | A ready-made graph step that runs the tool calls a model asked for. This project writes that step by hand instead. | sub-stage 3.2 | [guide](code-walkthrough-langgraph-langchain.md) |
| 🟪 **Vector database** | A database built to store embeddings and quickly find the nearest ones. Qdrant is ours. | V2 seed | [V2 record](v2-baseline/part-1-foundations/03-basic-rag.md) |
| 🟪 **Vector search** | Finding the stored texts whose embeddings are closest to the question's embedding. | V2 seed | [V2 record](v2-baseline/part-1-foundations/03-basic-rag.md) |
| 🟪 **Vector store** | A framework's wrapper over a vector database, for adding and searching embeddings. | sub-stage 5.5 | [guide](code-walkthrough-langgraph-langchain.md) |
| 🟪 **Vision model** | A language model that accepts an image together with text and answers about what the image shows. Not every model can: free-tier lists say which ones take image input. | E8 |  |

## 🟦 AI framework, library or tools

Software you install or call to build, run or check AI features.

| Term | In plain words | Matters from | Read more |
| --- | --- | --- | --- |
| 🟦 **Cypher** | Neo4j's query language for graphs: you draw the pattern of things and relations you want, and it returns what matches. | E7 |  |
| 🟦 **Docling** | Reads PDFs, Word files and spreadsheets and turns them into clean text for chunking. | sub-stage 4.2 |  |
| 🟦 **FastEmbed** | Libraries that make embeddings on your own computer with open models, with no API key. | sub-stage 4.3 |  |
| 🟦 **Guardrails AI** | An open-source Python framework of validators that check a model's output. | later |  |
| 🟦 **LangChain** | A large toolkit of building blocks for model-based apps; LangGraph is built by the same team. | V2 seed |  |
| 🟦 **Langfuse** | Open-source tracing for model apps: it shows every model call and agent step with its cost and time. | sub-stage 5.1 |  |
| 🟦 **LangGraph** | A framework that models an agent's steps as a graph, with saved state and pauses for human approval. | sub-stage 3.2 |  |
| 🟦 **LiteLLM** | One interface to many model providers, with fallback, retries and rate-limit handling. | sub-stage 1.2 |  |
| 🟦 **LlamaIndex** | A toolkit focused on connecting models to your documents (retrieval and indexing). | sub-stage 4.1 |  |
| 🟦 **LLMGraphTransformer** | A LangChain class that asks a chat model to read text into nodes and relationships, limited to the types you allow. It lives in the langchain-experimental package. | E7 |  |
| 🟦 **MCP** | Model Context Protocol: an open standard for exposing tools to models. FastMCP is the Python library for building such a tool server. | V2 seed | [V2 record](v2-baseline/part-4-autonomy-protocols/09-tool-calling-mcp.md) |
| 🟦 **NeMo Guardrails** | NVIDIA's open-source framework for rules around what a model may say or do. | sub-stage 5.3 |  |
| 🟦 **Presidio** | Microsoft's open-source tool that finds and masks personal data in text. | sub-stage 5.3 |  |
| 🟦 **promptfoo** | A tool that sends test questions to the running app and grades the answers. | V2 seed | [guide](../evals/README.md) |
| 🟦 **Pydantic AI / OpenAI Agents SDK** | Agent and structured-output libraries we only compare against, not adopt by default. | sub-stage 7 |  |
| 🟦 **Ragas / DeepEval** | Libraries that score answer quality (is it grounded in the sources, does it address the question). | sub-stage 5.2 |  |
| 🟦 **Spring AI** | Java-world counterparts of the Python AI frameworks, noted for the optional Spring Boot track. | later |  |

## 🟩 AI data store or services

A database or hosted service that holds or serves AI data and models.

| Term | In plain words | Matters from | Read more |
| --- | --- | --- | --- |
| 🟩 **Google AI Studio** | Google's service where you get a free key for Gemini models, including the embedding model we use. | V2 seed |  |
| 🟩 **Groq** | A hosted inference service with a free tier, one of the providers V3 may fall back to. | sub-stage 1.2 |  |
| 🟩 **Hugging Face** | The main hub for sharing open models and datasets. | sub-stage 4.3 |  |
| 🟩 **Neo4j** | A graph database. Graph RAG uses it to store the things and relations read out of the documents and to look up the relations around them. | E7 |  |
| 🟩 **Ollama** | Ran a small open model on your own computer. V3 removed it in sub-stage 1.3 (cloud only). | V2 seed | [V2 record](v2-baseline/part-1-foundations/02-first-llm-chat.md) |
| 🟩 **OpenRouter** | A hosted gateway to many models, including free ones, behind one API key. | V2 seed | [V2 record](v2-baseline/part-2-grounded-intelligence/04-cloud-llm-provider.md) |
| 🟩 **pgvector** | A Postgres extension that stores embeddings inside Postgres. V2 used it first, then moved to Qdrant. | V2 seed |  |
| 🟩 **Qdrant** | The vector database we run. It stores each chunk's embedding and finds the closest ones to a question. | V2 seed | [V2 record](v2-baseline/part-1-foundations/03-basic-rag.md) |
| 🟩 **Together.ai** | A hosted inference service that gives free starting credits. | sub-stage 1.2 |  |

## 🟧 AI models

A trained model that generates text, makes embeddings or classifies input.

| Term | In plain words | Matters from | Read more |
| --- | --- | --- | --- |
| 🟧 **Gemini** | Google's family of models. We use its embedding model, gemini-embedding-001. | V2 seed |  |
| 🟧 **gemini-embedding-001** | Google's embedding model: turns text into 768 numbers. It makes every vector we store. | V2 seed |  |
| 🟧 **Gemma** | Google's family of open models, available on free tiers. | sub-stage 1.1 |  |
| 🟧 **LFM** | Liquid AI's small language models; one is our default free cloud model. | V2 seed |  |
| 🟧 **Llama Guard** | A model trained to classify whether a message is safe or unsafe. | sub-stage 5.3 |  |
| 🟧 **mxbai-embed-large** | An open embedding model V2 used locally before switching to Google's. | V2 seed |  |
| 🟧 **Nemotron** | NVIDIA's family of open models. | sub-stage 1.1 |  |
| 🟧 **Qwen** | An open model family from Alibaba. We ran the small 3-billion-parameter size locally in V2. | V2 seed |  |

## Ordinary software (not marked)

These are common in any enterprise application, not specific to AI:

- Web and API: React, Vite, TypeScript, FastAPI, Uvicorn, Spring Boot
- Data: PostgreSQL, asyncpg, Alembic, SQLAlchemy
- Build and run: Docker, Docker Compose, uv, npm, just
- Quality and delivery: GitHub Actions, ruff, mypy, ESLint, pytest, Vitest, Dependabot, Trivy, gitleaks, GHCR
- Operations: logging, request IDs, settings, health checks, OpenTelemetry

## Adding or changing a term

1. Edit [`ai-terms.yaml`](ai-terms.yaml): one entry per term, with a plain-words meaning.
2. Run `just ai-terms`. It re-marks every target doc and regenerates this page.
3. Commit the result. CI runs `just ai-terms-check` and fails if anything is out of date.
