"""Entry point of the Multimodal RAG chat run: tracing and the request's starting state around
`workflow/graphs/image_chat_graph.py`, and the shape of the response.

The response is the RAG route's (`message`, `citations`, `usage`, `guardrail`) plus an `images` object: what the image
search and the look step did, and every image that was handed to the answer, numbered after the document chunks (an
image's `number` is the `[n]` the answer cites). A run never writes anything.
"""

from app import tracing
from app.agent.workflow.graphs.image_chat_graph import build_image_chat_graph
from app.agent.workflow.state import ImageChatState
from app.memory.turn import Turn
from app.rag.retrieve import RetrievedChunk
from app.routes.chat import ChatRequest, _citation

RECURSION_LIMIT = 20  # LangGraph's own backstop; a run takes four node visits


def build_response(final: ImageChatState) -> dict:
    """The response body: message, citations (document chunks), images (status and sources), usage, guardrail."""
    chunks = [RetrievedChunk(**item) for item in final.get("found", [])]
    first = len(chunks) + 1
    read = {(r["source_path"], r.get("page")) for r in final.get("readings", [])}
    sources = []
    for i, item in enumerate(final.get("image_found", [])):
        picture = RetrievedChunk(**item)
        sources.append(
            {
                **({"page": picture.page} if picture.page is not None else {}),
                "number": first + i,
                "title": picture.document_title,
                "sourcePath": picture.source_path,
                "companyName": picture.company_name,
                "similarity": picture.similarity,
                "caption": picture.content[:300],
                "readFromPicture": (picture.source_path, picture.page) in read,
            }
        )
    body: dict = {
        "message": final["message"],
        "citations": [_citation(i, chunk) for i, chunk in enumerate(chunks)],
        "images": {
            "search": final["images"],
            "look": final["look"],
            "sources": sources,
        },
    }
    if final.get("usage") is not None:
        body["usage"] = final["usage"]
    body["guardrail"] = final["guardrail"]
    return body


async def run(body: ChatRequest, turn: Turn | None = None) -> ImageChatState:
    """One request through the graph; the final state, not yet shaped as a response. With a memory turn the
    stored window goes before the request's own messages."""
    initial: ImageChatState = {
        "model": body.model,
        "question": body.messages[-1].content,
        "messages": [
            dict(m) for m in (turn.with_history(body.message_dicts) if turn else body.message_dicts)
        ],
    }
    with tracing.span("image_chat.run", "chain") as span:
        final: ImageChatState = await build_image_chat_graph().ainvoke(
            initial, config={"recursion_limit": RECURSION_LIMIT}
        )
        span.set(
            {
                "image.search_status": final["images"]["status"],
                "image.look_status": final["look"]["status"],
                "image.sources": len(final.get("image_found", [])),
                "image.model_calls": final["model_calls"],
            }
        )
        return final
