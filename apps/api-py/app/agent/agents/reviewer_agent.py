"""The Reviewer agent: checks the Analyst's recommendation against the same evidence.

Its verdict (approve or revise) is a real decision: it sends the Analyst back for another try. It
fails closed: an unreadable reply counts as "revise".
"""

from dataclasses import dataclass
from typing import Literal

from app.agent.agents.analyst_agent import Recommendation
from app.agent.agents.common import LlmCall, _str_list, parse_json_object
from app.llm.types import GenerationResult

REVIEWER_SYSTEM_PROMPT = (
    "You are the Reviewer agent. Check the Analyst's recommendation against the "
    "evidence. Approve only if the action and rationale are supported by the "
    "cited evidence and invent no facts. Reply with JSON only: "
    '{"verdict": "approve" or "revise", "reasons": ["<short reason>"]}.'
)


@dataclass
class Review:
    verdict: Literal["approve", "revise"]
    reasons: list[str]


def parse_review(reply: str) -> Review:
    """Fails closed: anything unreadable counts as 'revise', never 'approve'."""
    data = parse_json_object(reply)
    if data and data.get("verdict") in ("approve", "revise"):
        return Review(verdict=data["verdict"], reasons=_str_list(data.get("reasons")))
    return Review(verdict="revise", reasons=["Reviewer output could not be read."])


async def run_reviewer_agent(
    llm: LlmCall, evidence_text: str, recommendation: Recommendation
) -> tuple[Review, GenerationResult]:
    prompt = (
        f"Evidence:\n{evidence_text}\n\nRecommendation:\n"
        f"action: {recommendation.action}\nrationale: {recommendation.rationale}\n"
        f"cited evidence: {', '.join(recommendation.evidence) or 'none'}"
    )
    result = await llm("reviewer", REVIEWER_SYSTEM_PROMPT, [{"role": "user", "content": prompt}])
    return parse_review(result.content), result
