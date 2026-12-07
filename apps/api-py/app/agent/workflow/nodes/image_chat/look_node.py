"""Node `look`: a vision model reads the best one or two retrieved images again, with the question, failing open."""

import asyncio
import logging

from app import tracing
from app.agent.agents.vision_agent import run_vision_agent
from app.agent.workflow.nodes.markers import agent_node
from app.agent.workflow.state import ImageChatState
from app.config import get_settings
from app.multimodal.images import ImageRejected, read_pixels, resolve_source
from app.multimodal.vision import build_vision_chain

logger = logging.getLogger("app.multimodal")


def pictures_to_look_at(image_found: list[dict], limit: int) -> list[dict]:
    """The best distinct pictures among the caption chunks (a picture can have several chunks), best first."""
    seen: set[tuple[str, int | None]] = set()
    chosen: list[dict] = []
    for chunk in image_found:
        key = (chunk["source_path"], chunk.get("page"))
        if key not in seen:
            seen.add(key)
            chosen.append(chunk)
    return chosen[:limit]


@agent_node("vision")
async def look_node(state: ImageChatState) -> ImageChatState:
    """Shows the best pictures to a vision model together with the question. A caption is written once for every
    possible question, so it may lack the one number asked for; the picture itself has it.

    FAILS OPEN: with `MULTIMODAL_LOOK=off`, a missing key or package, a picture that cannot be opened or a model
    chain that fails, the answer is written from the captions alone and the response says what happened (the class
    of the error only). A path from the index is only opened inside the images folder (`resolve_source`)."""
    settings = get_settings()
    if settings.multimodal_look != "on":
        return {"readings": [], "look": {"status": "skipped", "reason": "MULTIMODAL_LOOK=off"}}
    targets = pictures_to_look_at(state["image_found"], settings.look_max_images)
    question = state["messages"][-1][
        "content"
    ]  # the guarded question: a model never sees the raw text
    with tracing.span("image.look", "chain", {"image.attempted": len(targets)}) as span:
        try:
            chain = build_vision_chain()
        except Exception as exc:  # noqa: BLE001 - no key, no package, no chain: captions only
            logger.warning("image_look_unavailable error=%s", type(exc).__name__)
            span.set({"image.look_status": "unavailable"})
            return {"readings": [], "look": {"status": "unavailable", "reason": type(exc).__name__}}
        readings: list[dict] = []
        failed = 0
        for chunk in targets:
            try:
                source = resolve_source(chunk["source_path"], chunk.get("page"))
                if source is None:
                    raise ImageRejected("not a picture inside the images folder")
                pixels = await asyncio.to_thread(
                    read_pixels, source
                )  # file and PDF work: off the event loop
                text = await run_vision_agent(chain, question, pixels)
                readings.append(
                    {"source_path": chunk["source_path"], "page": chunk.get("page"), "text": text}
                )
            except Exception as exc:  # noqa: BLE001 - one unreadable picture must not stop the answer
                failed += 1
                logger.warning("image_look_failed error=%s", type(exc).__name__)
        status = "unavailable" if not readings else "partial" if failed else "ok"
        span.set({"image.look_status": status, "image.read": len(readings)})
    return {
        "readings": readings,
        "look": {"status": status, "images": len(readings), "attempted": len(targets)},
        "model_calls": state["model_calls"] + len(targets),
    }
