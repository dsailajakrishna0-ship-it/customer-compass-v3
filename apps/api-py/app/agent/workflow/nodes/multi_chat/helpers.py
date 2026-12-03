"""Helpers the multi-source chat nodes share (not nodes themselves)."""

from dataclasses import asdict, replace

from app.agent.workflow.nodes.common import finding_from
from app.agent.workflow.state import MultiState
from app.guardrails.prompt_guard import build_report
from app.rag.knowledge_bases import all_knowledge_bases
from app.rag.multi_source import KbChunk
from app.rag.retrieve import RetrievedChunk

ENDPOINT = "chat/multi"
NOTHING_FOUND = "I could not find any ingested documents relevant to that question."


def kb_chunk(item: dict) -> KbChunk:
    return KbChunk(item["knowledge_base"], RetrievedChunk(**item["chunk"]))


def stored(chunk: KbChunk) -> dict:
    return {"knowledge_base": chunk.knowledge_base, "chunk": asdict(chunk.chunk)}


def labelled(chunk_in: KbChunk, clean_text: str) -> RetrievedChunk:
    """The chunk as the model sees it: cleaned text, and the knowledge base in the source line."""
    chunk = chunk_in.chunk
    return replace(
        chunk,
        document_title=f"[{chunk_in.knowledge_base}] {chunk.document_title}",
        content=clean_text,
    )


def answer_hints(found: list[KbChunk]) -> str:
    """The one-line style hints of the knowledge bases that supplied the chunks (the project pages ask
    for commands quoted exactly, with their page). Written by us, never taken from a document."""
    used = {item.knowledge_base for item in found}
    return "\n".join(
        kb.answer_hint for kb in all_knowledge_bases() if kb.id in used and kb.answer_hint
    )


def report_of(state: MultiState):
    return build_report(
        (finding_from(state["question_finding"]), "user_input"),
        *[(finding_from(f), f["location"]) for f in state.get("findings", [])],
    )
