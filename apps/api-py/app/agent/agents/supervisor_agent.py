"""The Supervisor agent: proposes which specialist works next.

This is a real decision, but a constrained one: the model only proposes, and the rules in
`workflow/nodes/supervised/rules.py` (code) accept it only when it is on the allowed list.
"""

from dataclasses import dataclass

from app.agent.agents.common import LlmCall, parse_json_object
from app.llm.types import GenerationResult

MAX_QUERY_CHARS = 200  # the longest search words the supervisor may write

SUPERVISOR_SYSTEM_PROMPT = """You are the Supervisor of a team of specialists that prepare an account follow-up for a CRM user.
Specialists:
- crm_facts: identifies the customer and loads CRM facts, open deals and recent interactions.
- researcher: searches the knowledge bases (customer documents and other handbooks) for background relevant to the request.
- analyst: proposes a next action, citing the evidence.
- reviewer: checks the analyst's proposal against the evidence.
- drafter: writes the follow-up task note for the user to confirm.
- answerer: answers a plain question from the evidence (used instead of the analyst, reviewer and drafter when the request is a question, not a follow-up).
- FINISH: stop (only once the note or the answer is written, or no customer was found).

Each turn you are told the state of the work and which choices are allowed now. Choose ONE from the allowed list. Use the researcher when more background would help the analyst; skip it when the CRM facts already answer the request. When you choose the researcher you may add a "query": the exact words to search for (a few words, at most 200 characters); leave it out to search with the request itself.
Reply with JSON only, no other text:
{"next": "<name>", "reason": "<one short sentence>", "query": "<optional>"}"""


@dataclass(frozen=True)
class Proposal:
    """What the model proposed (`next` is None when its answer could not be read) and why."""

    next: str | None
    reason: str = ""
    query: str | None = None  # the supervisor's own search words (only used for the researcher)


def clean_query(query: str | None) -> str | None:
    """The supervisor's own search words: model-written text used as a search string, so it is trimmed,
    collapsed and bounded; anything empty is ignored."""
    if query is None:
        return None
    text = " ".join(query.split())
    return text[:MAX_QUERY_CHARS] if text else None


def parse_proposal(reply: str) -> Proposal:
    data = parse_json_object(reply)
    if not data or not isinstance(data.get("next"), str):
        return Proposal(None)
    reason = data.get("reason")
    query = data.get("query")
    return Proposal(
        data["next"].strip(),
        reason if isinstance(reason, str) else "",
        query if isinstance(query, str) else None,
    )


async def run_supervisor_agent(
    llm: LlmCall, request: str, summary: str, choices: list[str]
) -> tuple[Proposal, GenerationResult]:
    prompt = (
        f"Request: {request}\n\nState of the work:\n{summary}\n\nAllowed now: {', '.join(choices)}"
    )
    result = await llm(
        "supervisor", SUPERVISOR_SYSTEM_PROMPT, [{"role": "user", "content": prompt}]
    )
    return parse_proposal(result.content), result
