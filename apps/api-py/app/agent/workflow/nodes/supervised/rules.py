"""The rules (code) around the supervisor: what may run now, which team runs, how the state is summarised.

The supervisor model only proposes; these rules decide what is accepted. Not a node.
"""

from app.agent.runtime.policies import needs_agent
from app.agent.workflow.state import SupervisorState

FINISH = "FINISH"
SPECIALISTS = ["crm_facts", "researcher", "analyst", "reviewer", "drafter", "answerer"]
MAX_RESEARCH = 2  # how often the researcher may run in one request
RESEARCH_CHUNKS = 4  # chunks it asks every knowledge base for


def ran(state: SupervisorState, specialist: str) -> int:
    return int(state.get("ran", {}).get(specialist, 0))


def counted(state: SupervisorState, specialist: str) -> dict:
    return {**state.get("ran", {}), specialist: ran(state, specialist) + 1}


def review_current(state: SupervisorState) -> bool:
    """True when the stored review is of the current recommendation (not an earlier one)."""
    return state.get("review_version", -1) == state.get("rec_version", 0)


def allowed(state: SupervisorState, max_revisions: int) -> list[str]:
    """The specialists that may run now, the fixed pipeline's next step first. Preconditions are code:
    the analyst needs evidence, the reviewer a recommendation, the drafter a reviewed recommendation that
    was approved or is out of revisions; FINISH needs the note (or no customer found)."""
    if ran(state, "crm_facts") == 0:
        return ["crm_facts"]  # nothing else is possible before the customer is known
    if is_answer_mode(state):
        return _allowed_for_question(state)
    if not state.get("company"):
        return [FINISH]  # no customer found: stop
    if state.get("task_note"):
        return [FINISH]
    research = ran(state, "researcher") < MAX_RESEARCH
    if "recommendation" not in state:
        return ["analyst", *(["researcher"] if research else [])]
    reviewed = "review" in state and review_current(state)
    if not reviewed:
        return ["reviewer"]
    approved = state["review"]["verdict"] == "approve"
    if approved or state.get("revisions", 0) >= max_revisions:
        return ["drafter"]
    # sent back by the reviewer: another try, with its reasons
    return ["analyst", *(["researcher"] if research else [])]


def _allowed_for_question(state: SupervisorState) -> list[str]:
    """A plain question: the researcher first (the CRM facts are in the evidence when a customer was
    named), then the answerer; the supervisor may send the researcher out once more, with its own
    search words, before the answer is written."""
    if state.get("answer") is not None:
        return [FINISH]
    if ran(state, "researcher") == 0:
        return ["researcher"]
    more = ["researcher"] if ran(state, "researcher") < MAX_RESEARCH else []
    return ["answerer", *more]


def mode_of(message: str) -> str:
    """Which team runs, decided in code (never by the supervisor, so the approval gate cannot depend on
    a model's mood): the rule that already separates a follow-up from a simple question."""
    return "task" if needs_agent(message) else "answer"


def is_answer_mode(state: SupervisorState) -> bool:
    return state.get("mode", "task") == "answer"


def summary(state: SupervisorState) -> str:
    company = state.get("company")
    recommendation = state.get("recommendation")
    review = state.get("review")
    return "\n".join(
        [
            f"- customer: {company['name'] if company else 'not identified yet'}",
            f"- evidence items: {len(state.get('evidence', []))}",
            f"- researcher runs: {ran(state, 'researcher')}",
            f"- recommendation: {recommendation['action'] if recommendation else 'none yet'}",
            "- review: "
            + (
                f"{review['verdict']} {review['reasons']}"
                if review and review_current(state)
                else "none yet"
            ),
            *(
                [
                    "- kind of request: a plain question (the answerer writes the answer)",
                    f"- answer: {'written' if state.get('answer') is not None else 'not written'}",
                ]
                if is_answer_mode(state)
                else [
                    "- kind of request: an account follow-up",
                    f"- task note: {'written' if state.get('task_note') else 'not written'}",
                ]
            ),
        ]
    )
