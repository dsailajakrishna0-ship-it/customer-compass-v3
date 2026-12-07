"""The state of each graph: what it remembers between nodes. Plain data only (dicts, lists, strings)."""

from typing import TypedDict


class AgentState(TypedDict, total=False):
    """Everything the account-review graph remembers between nodes. Plain data only."""

    message: str
    question_finding: dict  # the guarded request: {neutralized_text, matched_patterns, ...}
    company: dict | None  # {"id", "name"}; None when the request names no CRM company
    company_names: list[str]  # every CRM company, for the cross-customer output scan
    evidence: list[dict]  # [{"label": "E1", "source": ..., "text": ...}, ...]
    findings: list[dict]  # guard findings on stored text: {"location", ...GuardFinding fields}
    recommendation: dict  # {"action", "rationale", "evidence", "structured"}
    review: dict  # {"verdict", "reasons"}
    feedback: list[str] | None  # the reviewer's reasons, handed back to the analyst
    revisions: int
    task_note: str
    output_findings: dict  # {"action", "rationale", "note"} each a GuardFinding as a dict
    flagged: dict  # {"flagged": bool, "reasons": [...]}
    status: str  # "completed" or "company_not_found"
    approved: bool  # the user's answer at the gate
    result: dict  # what the write node returned


class SupervisorState(AgentState, total=False):
    """The account agent's state plus what the supervisor keeps: its decisions and how often each
    specialist has run. Plain data only."""

    next: str  # the specialist chosen for this turn, or FINISH
    turns: list[
        dict
    ]  # every decision: {"turn", "next", "source", "reason", "allowed", "proposed"?}
    ran: dict  # specialist name -> how many times it has run
    rec_version: (
        int  # counts the analyst's proposals, so a review is known to be of the current one
    )
    review_version: int  # which proposal the stored review is of
    mode: str  # "task" (an account follow-up) or "answer" (a plain question); chosen in code
    research_query: str  # the supervisor's own search words for the next researcher run ("" = none)
    answer: str  # the answerer's text (or the fixed "could not find" text), after the output guard
    cited: list[str]  # the evidence labels the answer cites (only labels that exist)
    grounded: bool  # False when the answer cited no existing label and was replaced


class MultiState(TypedDict, total=False):
    """Everything the multi-source chat graph remembers between nodes. Plain data only (a test keeps it
    JSON-clean)."""

    strategy: str
    model: str | None
    question: str  # the original text: retrieval uses it
    messages: list[dict]  # earlier turns, then the guarded question: what a model may see
    question_finding: dict  # {neutralized_text, matched_patterns, matched_snippets}
    targets: list[str]  # knowledge base ids to search (route, all)
    routing: dict  # strategy, searched, reason (route)
    found: list[dict]  # [{"knowledge_base": id, "chunk": {...RetrievedChunk fields...}}, ...]
    findings: list[dict]  # guard findings on chunks and tool results: {"location", ...}
    model_calls: int
    # the agent's loop
    conversation: list[dict]
    pending_calls: list[dict]  # the tool calls of the last model reply
    rounds: int
    used: list[dict]  # searches that really ran: {"knowledgeBase", "query", "results"}
    searched: list[str]  # knowledge bases the agent searched, in first-use order
    last_content: str
    usage: dict | None
    # the result
    message: str
    guardrail: dict


class GraphChatState(TypedDict, total=False):
    """Everything the Graph RAG chat graph (`POST /chat/graph`, E7) remembers between nodes. Plain data only."""

    model: str | None
    question: str  # the original text: retrieval uses it
    messages: list[dict]  # earlier turns, then the guarded question: what a model may see
    question_finding: dict  # {neutralized_text, matched_patterns, matched_snippets}
    found: list[dict]  # the best chunks from Qdrant, as RetrievedChunk fields
    facts: list[dict]  # relations around what those chunks mention: GraphFact fields
    graph: dict  # what the graph step did: {"status": ok | empty | unavailable | skipped, "hops", "reason"}
    findings: list[dict]  # guard findings on chunk and graph text: {"location", ...}
    model_calls: int
    usage: dict | None
    message: str
    guardrail: dict


class ImageChatState(TypedDict, total=False):
    """Everything the Multimodal RAG chat graph (`POST /chat/images`, E8) remembers between nodes. Plain data only."""

    model: str | None
    question: str  # the original text: retrieval uses it
    messages: list[dict]  # earlier turns, then the guarded question: what a model may see
    question_finding: dict  # {neutralized_text, matched_patterns, matched_snippets}
    found: list[dict]  # the best document chunks from Qdrant, as RetrievedChunk fields
    image_found: list[
        dict
    ]  # the best image-caption chunks from the image collection, as RetrievedChunk fields
    images: dict  # what the image search did: {"status": ok | empty | unavailable, "reason"}
    readings: list[dict]  # what a vision model read from the best images: {source_path, page, text}
    look: dict  # what the look step did: {"status": ok | partial | skipped | unavailable, "images", "reason"}
    findings: list[dict]  # guard findings on chunk, caption and reading text: {"location", ...}
    model_calls: int
    usage: dict | None
    message: str
    guardrail: dict
