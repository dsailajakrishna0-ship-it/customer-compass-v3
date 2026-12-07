"""Reading chunks into graph documents with LangChain's `LLMGraphTransformer`.

The transformer builds its own prompt from the allowed schema (`schema.py`), asks a chat model for nodes and
relationships, and returns `GraphDocument`s. Two choices:

- `ignore_tool_usage=True`: the model is asked for JSON in plain text instead of through tool calling, because the
  free-tier models we use do not all support tool calling or structured output;
- the model is `ChatOpenAI` pointed at OpenRouter (an OpenAI-compatible endpoint), the same key and the same model
  list as the rest of the app. Ingestion is a batch job, not a request path, so it does not go through our gateway's
  fallback chain: a chunk the model fails on is skipped and counted (see `ingest.py`).

`langchain-experimental`, where `LLMGraphTransformer` lives, is marked "no longer actively maintained" by its
authors; ADR 0049 records that and the maintained alternative (`neo4j-graphrag`'s `SimpleKGPipeline`).
"""

from __future__ import annotations

from typing import Any

from app.config import get_model_catalog, get_settings
from app.graphrag import require
from app.graphrag.schema import ALLOWED_NODES, ALLOWED_RELATIONSHIPS, INSTRUCTIONS

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"


def extraction_model_name() -> str:
    settings = get_settings()
    return (
        settings.graph_extract_model
        or settings.openrouter_model
        or get_model_catalog().openrouter.default
    )


def chat_model() -> Any:
    """The extraction model: LangChain's `ChatOpenAI` over OpenRouter. Temperature 0: the same chunk should
    give the same graph."""
    settings = get_settings()
    key = settings.openrouter_api_key.get_secret_value()
    if not key:
        raise RuntimeError(
            "Graph extraction needs a model. Set OPENROUTER_API_KEY (a free key from openrouter.ai)."
        )
    openai = require("langchain_openai")
    return openai.ChatOpenAI(
        model=extraction_model_name(),
        api_key=key,
        base_url=OPENROUTER_BASE_URL,
        temperature=0,
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
    )


def build_transformer(llm: Any | None = None) -> Any:
    """The `LLMGraphTransformer` for our schema. `llm` is any LangChain chat model (tests pass a fake)."""
    experimental = require("langchain_experimental.graph_transformers")
    return experimental.LLMGraphTransformer(
        llm=llm if llm is not None else chat_model(),
        allowed_nodes=ALLOWED_NODES,
        allowed_relationships=ALLOWED_RELATIONSHIPS,
        strict_mode=True,
        ignore_tool_usage=True,
        additional_instructions=INSTRUCTIONS,
    )
