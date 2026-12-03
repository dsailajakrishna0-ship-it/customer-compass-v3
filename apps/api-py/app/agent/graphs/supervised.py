"""The supervisor and its specialists as a graph (a Python-edition extension, E3.1/E3.2, ADRs 0033 and 0034;
the twin of the Java edition's E3, which is not part of the contract shared by the two editions).

Where the account follow-up graph (`graphs/account_review.py`) is a fixed pipeline, here a supervisor
decides, turn by turn, which specialist works next, and every specialist hands control back:

    START -> supervisor -> crm_facts | researcher | analyst | reviewer | drafter | answerer -> supervisor ... -> END

The supervisor is a model, so what it may choose is enforced in code (`nodes/supervised/rules.py`): only
specialists whose preconditions hold are allowed; an unreadable or disallowed answer is replaced by the next
step the fixed pipeline would take; the researcher can only run so often; a run ends only when the task note
exists (or no customer was found). When only one specialist is allowed no model call is made at all.

The NAME STRINGS ("supervisor", "crm_facts", ...) are not Python names: they are stored in saved runs,
shown in traces and API responses and used by tests. Never rename one; only the functions may change.

A completed follow-up run pauses at the same approval gate as `/agent/recommend`; a plain question runs the
answer team (crm_facts, researcher, answerer) and ends with an answer, no task and no gate.
"""

from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agent.nodes.supervised.answer_question import answer_question
from app.agent.nodes.supervised.check_proposal import check_proposal
from app.agent.nodes.supervised.choose_next import after_supervisor, choose_next
from app.agent.nodes.supervised.draft_note import draft_note
from app.agent.nodes.supervised.load_crm_facts import load_crm_facts
from app.agent.nodes.supervised.propose_action import propose_action
from app.agent.nodes.supervised.research import research
from app.agent.nodes.supervised.rules import FINISH, SPECIALISTS
from app.agent.state import SupervisorState

# graph node name (persisted: do not rename) -> the function that runs it
NODES: dict[str, Any] = {
    "supervisor": choose_next,
    "crm_facts": load_crm_facts,
    "researcher": research,
    "analyst": propose_action,
    "reviewer": check_proposal,
    "drafter": draft_note,
    "answerer": answer_question,
}


def build_graph():
    """The supervisor and its specialists. It holds no per-run state (the run's context travels in the
    config), so it is compiled once."""
    graph = StateGraph(SupervisorState)
    for name, node in NODES.items():
        graph.add_node(name, node)
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges(
        "supervisor", after_supervisor, {**{name: name for name in SPECIALISTS}, FINISH: END}
    )
    for name in SPECIALISTS:
        graph.add_edge(name, "supervisor")  # every specialist hands control back
    return graph.compile()
