"""The Vision agent of `POST /chat/images`: reads ONE retrieved image again, with the question in front of it.

A caption is written once, at ingestion, for every possible question; it cannot hold every number in a chart. So for the
best one or two images the question is asked of the picture itself: one model call with the image and the question, one
plain-text reading back. The agent only reads: it never calls tools and never decides what runs next.

Like the Knowledge agent it does not use the `LlmCall` seam, because that seam is text only (`ChatMessage.content` is a
string) and an image cannot travel through it without changing every agent; the call is a LangChain chain
(`app/multimodal/vision.py`). The reading is model output about an UNTRUSTED picture: the node that runs this agent scans
and neutralizes it before any answer step sees it.
"""

from typing import Any

from app.multimodal.images import LoadedImage
from app.multimodal.vision import LOOK_PROMPT, describe

READING_MAX_CHARS = (
    1200  # a reading longer than this is cut: the answer needs a few facts, not an essay
)


async def run_vision_agent(chain: Any, question: str, image: LoadedImage) -> str:
    """The model's reading of one image for one question, as plain text."""
    text = await describe(chain, LOOK_PROMPT.format(question=question), image)
    return text[:READING_MAX_CHARS]
