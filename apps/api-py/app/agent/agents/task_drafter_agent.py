"""The Task Drafter agent: writes the short follow-up task note the user confirms."""

from app.agent.agents.analyst_agent import Recommendation
from app.agent.agents.common import TASK_NOTE_MAX_CHARS, LlmCall, parse_json_object
from app.llm.types import GenerationResult

DRAFTER_SYSTEM_PROMPT = (
    "You are the Task Drafter agent. Turn the approved recommendation into one "
    "short follow-up task note (max 200 characters) a sales rep can act on. "
    'Reply with JSON only: {"task_note": "<note>"}.'
)


def clean_task_note(text: str) -> str:
    return " ".join(text.split())[:TASK_NOTE_MAX_CHARS]


async def run_task_drafter_agent(
    llm: LlmCall, recommendation: Recommendation
) -> tuple[str, GenerationResult]:
    prompt = f"Approved recommendation:\naction: {recommendation.action}\nrationale: {recommendation.rationale}"
    result = await llm("task_drafter", DRAFTER_SYSTEM_PROMPT, [{"role": "user", "content": prompt}])
    data = parse_json_object(result.content)
    note = data.get("task_note") if data else None
    if not isinstance(note, str) or not note.strip():
        note = recommendation.action
    return clean_task_note(note), result
