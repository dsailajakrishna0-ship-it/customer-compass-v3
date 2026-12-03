"""Node `run_tools`: run the searches the model asked for."""

from app.agent.agents.knowledge_agent import MAX_TOOL_ITERATIONS
from app.agent.workflow.nodes.common import finding_dict
from app.agent.workflow.nodes.markers import plain_node
from app.agent.workflow.nodes.multi_chat.helpers import stored
from app.agent.workflow.state import MultiState
from app.guardrails.prompt_guard import scan_and_neutralize, wrap_untrusted_context
from app.llm.types import ToolCall
from app.rag.knowledge_bases import KnowledgeBase, all_knowledge_bases, search_knowledge_base
from app.rag.multi_source import TOP_K, KbChunk


@plain_node
async def run_tools_node(state: MultiState) -> MultiState:
    """Run the searches the model asked for. The model's arguments are untrusted input: a bad call comes
    back to the model as a readable result and is not recorded as used."""
    conversation = list(state["conversation"])
    found = list(state["found"])
    used = list(state["used"])
    searched = list(state["searched"])
    findings = list(state["findings"])
    known = all_knowledge_bases()
    for data in state["pending_calls"]:
        call = ToolCall(**data)
        text = await _search_for_model(call, known, found, used, searched, findings)
        conversation.append({"role": "tool", "tool_call_id": call.id, "content": text})
    return {
        "conversation": conversation,
        "found": found,
        "used": used,
        "searched": searched,
        "findings": findings,
        "pending_calls": [],
    }


async def _search_for_model(
    call: ToolCall,
    known: list[KnowledgeBase],
    found: list[dict],
    used: list[dict],
    searched: list[str],
    findings: list[dict],
) -> str:
    if call.name != "search_knowledge_base":
        return wrap_untrusted_context(f'Unknown tool "{call.name}".')
    kb_id, query = call.arguments.get("knowledge_base"), call.arguments.get("query")
    if call.error or not isinstance(kb_id, str) or not isinstance(query, str) or not query.strip():
        return wrap_untrusted_context("search_knowledge_base needs knowledge_base and query.")
    kb = next((k for k in known if k.id == kb_id), None)
    if kb is None:
        choices = ", ".join(k.id for k in known)
        return wrap_untrusted_context(
            f'Unknown knowledge base "{kb_id}". Choose one of: {choices}.'
        )
    chunks = await search_knowledge_base(kb, query, TOP_K)
    if kb.id not in searched:
        searched.append(kb.id)
    used.append({"knowledgeBase": kb.id, "query": query, "results": len(chunks)})
    if not chunks:
        return wrap_untrusted_context(f"No relevant documents in {kb.id}.")
    shown = []
    for chunk in chunks:
        finding = scan_and_neutralize(chunk.content)
        findings.append(finding_dict(finding, "tool: search_knowledge_base"))
        found.append(stored(KbChunk(kb.id, chunk)))
        location = f", {chunk.location}" if chunk.location else ""
        shown.append(
            f"[{len(found)}] Source: [{kb.id}] {chunk.document_title} ({chunk.doc_type}{location})\n"
            f"{finding.neutralized_text}"
        )
    return wrap_untrusted_context("\n\n".join(shown))


def after_tools(state: MultiState) -> str:
    # the loop ends after the last allowed turn; the model is then made to answer
    return "force_final" if state["rounds"] >= MAX_TOOL_ITERATIONS else "agent_turn"
