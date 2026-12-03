"""What every agent shares: the role names, the model-call seam and the safe JSON helpers.

An agent here is a role with its own system prompt, one model call (`llm(role, prompt, messages)`)
and a parser for the reply. The files next to this one are one agent each.
"""

import json
import re
from collections.abc import Awaitable
from typing import Any, Literal, Protocol

from app.llm.types import ChatMessage, GenerationResult

# Which agent is asking. It travels with every model call, so logs, traces and test fakes can tell the
# agents apart without looking at the wording of their prompts.
AgentRole = Literal["analyst", "reviewer", "task_drafter", "supervisor", "answerer"]


class LlmCall(Protocol):
    """One LLM call: (agent role, system prompt, messages) -> result. The workflow binds the model.

    `tools` (OpenAI-style function definitions) is passed only by the prebuilt agent
    (`AGENT_IMPL=frameworks`, Stage 5.5), whose model may answer with tool calls; the manual agents
    never pass it, and then `messages` are plain user/assistant turns."""

    def __call__(
        self,
        role: AgentRole,
        system_prompt: str,
        messages: list[ChatMessage] | list[dict[str, Any]],
        /,
        tools: list[dict] | None = None,
    ) -> Awaitable[GenerationResult]: ...


TASK_NOTE_MAX_CHARS = 300


def parse_json_object(text: str) -> dict | None:
    """Takes the outermost {...} from a model reply (models often add prose or
    code fences around JSON). Returns None if nothing parses."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        parsed = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def _str_list(value: object) -> list[str]:
    return [str(item) for item in value] if isinstance(value, list) else []


EVIDENCE_LABEL = re.compile(r"^(E\d+)\b", re.MULTILINE)


def labels_in(evidence_text: str) -> set[str]:
    return set(EVIDENCE_LABEL.findall(evidence_text))
