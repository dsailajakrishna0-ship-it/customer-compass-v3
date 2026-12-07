"""Image ingestion: every picture is captioned by a vision model, and the captions take the usual road (`just image-ingest`).

    images -> a vision model writes a caption -> the same chunker -> the same embeddings -> Qdrant (`<collection>_images`)

Like the document ingestion it has a read-only phase first (every image is read, captioned and embedded, in memory)
and a replace phase after it (the image collection is recreated and filled), so a run that fails halfway leaves the
previous index as it was, and running it again never duplicates. It never touches the CRM collection, the
`documents` table or the ingestion runs: the captions live in a collection of their own, searched with
`using_collection(...)` (the mechanism of the extra knowledge bases, ADR 0029).

An image the layer refuses (too big, not a real picture) or the model cannot caption is SKIPPED and COUNTED, not fatal:
free-tier vision models are rate-limited and unreliable, and the summary says how many images produced nothing. When
EVERY image failed, nothing is replaced and the run raises, so a missing key never wipes a working index.

The point stores the picture's path (`source_path`) and, for a PDF, its page, so a citation can name the picture and
the answer step can look at it again. The caption text is what is embedded and searched (a caption written for the
search index, with the picture's title in front).
"""

from __future__ import annotations

import logging
import sys
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from qdrant_client.models import PointStruct

from app.config import get_settings
from app.multimodal import COLLECTION_SUFFIX, DOC_TYPE
from app.multimodal.images import ImageRejected, ImageSource, list_images, read_pixels
from app.multimodal.vision import CAPTION_PROMPT, build_vision_chain, describe, vision_model_ids
from app.rag.chunking import chunk_text
from app.rag.embeddings import embed_texts
from app.rag.ingest import _with_framework_metadata
from app.rag.qdrant_store import DENSE, SPARSE, recreate_collection, upsert_chunks, using_collection
from app.rag.sparse import document_vector

logger = logging.getLogger("app.multimodal.ingest")

INGEST_HINT = "Run `just image-ingest`"


def image_collection() -> str:
    """The Qdrant collection of the captions: `<QDRANT_COLLECTION>_images`."""
    return f"{get_settings().qdrant_collection}_{COLLECTION_SUFFIX}"


@dataclass
class ImageIngestSummary:
    images: int  # pictures found (a PDF counts one per page read)
    captioned: int  # pictures that now have a caption in the index
    failed: int  # pictures refused or not captioned (skipped)
    chunks: int  # caption chunks stored


@dataclass
class Captioned:
    source: ImageSource
    caption: str


async def caption_images(
    sources: list[ImageSource],
    chain: Any,
    on_progress: Callable[[int, int], None] | None = None,
) -> tuple[list[Captioned], int]:
    """Captions every picture, one at a time (free-tier rate limits). Returns the captions and how many pictures
    failed. Only the file name and the error class are logged, never the picture or the caption."""
    captioned: list[Captioned] = []
    failed = 0
    for number, source in enumerate(sources, start=1):
        try:
            pixels = read_pixels(source)
            caption = await describe(chain, CAPTION_PROMPT, pixels)
            captioned.append(Captioned(source, caption))
        except ImageRejected as exc:
            failed += 1
            logger.warning("image_refused file=%s reason=%s", source.path.name, exc)
        except Exception as exc:  # noqa: BLE001 - one bad model reply must not stop the batch
            failed += 1
            logger.warning(
                "image_caption_failed file=%s error=%s", source.path.name, type(exc).__name__
            )
        if on_progress:
            on_progress(number, len(sources))
    return captioned, failed


def caption_chunks(item: Captioned) -> list[str]:
    """The texts to embed and store for one picture: its caption cut by the usual chunker, each piece led by the
    picture's title (and company) so a search for the title finds it."""
    header = item.source.title + (
        f" (company: {item.source.company_name})" if item.source.company_name else ""
    )
    where = f" [page {item.source.page}]" if item.source.page is not None else ""
    return [f"Image: {header}{where}\n{chunk.content}" for chunk in chunk_text(item.caption)]


async def ingest_images(chain: Any, sources: list[ImageSource] | None = None) -> ImageIngestSummary:
    """Replaces the image collection with one built from the pictures. Raises when every picture failed (nothing is
    replaced)."""
    sources = sources if sources is not None else list_images()
    captioned, failed = await caption_images(
        sources, chain, on_progress=lambda n, total: _progress(n, total)
    )
    if sources and not captioned:
        raise RuntimeError(
            "The vision model could not caption any image, so the existing image index was left as it was. "
            "Check OPENROUTER_API_KEY and VISION_MODEL (the `vision` chain in models.yaml)."
        )
    prepared = [(item, caption_chunks(item)) for item in captioned]
    vectors = await embed_texts([text for _item, texts in prepared for text in texts])

    with using_collection(image_collection(), INGEST_HINT):
        await recreate_collection()
        offset = 0
        points: list[PointStruct] = []
        for document_id, (item, texts) in enumerate(prepared, start=1):
            embeddings = vectors[offset : offset + len(texts)]
            offset += len(texts)
            points += [
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector={DENSE: embeddings[i], SPARSE: document_vector(text)},
                    payload=_with_framework_metadata(
                        {
                            **({"page": item.source.page} if item.source.page is not None else {}),
                            "document_id": document_id,
                            "chunk_index": i,
                            "content": text,
                            "char_start": 0,
                            "char_end": len(text),
                            "document_title": item.source.title,
                            "source_path": item.source.source_path,
                            "doc_type": DOC_TYPE,
                            "company_id": None,
                            "company_name": item.source.company_name,
                        }
                    ),
                )
                for i, text in enumerate(texts)
            ]
        await upsert_chunks(points)
    return ImageIngestSummary(
        images=len(sources), captioned=len(captioned), failed=failed, chunks=len(points)
    )


def _progress(number: int, total: int) -> None:
    print(f"  read {number}/{total} images", file=sys.stderr, flush=True)


async def main() -> int:
    print(
        f"Captioning the sample images with {vision_model_ids()[0]} (then the rest of the chain) ..."
    )
    summary = await ingest_images(build_vision_chain())
    print(
        f"Image index written: {summary.captioned} of {summary.images} images captioned, "
        f"{summary.chunks} chunks stored ({summary.failed} images could not be read)."
    )
    return 0


if __name__ == "__main__":
    import asyncio

    from app.rag.qdrant_store import close_client

    async def _run() -> int:
        try:
            return await main()
        except (
            RuntimeError
        ) as exc:  # a missing key or package, or no image captioned: say it, no traceback
            print(f"Image ingestion stopped: {exc}", file=sys.stderr)
            return 1
        finally:
            await close_client()

    raise SystemExit(asyncio.run(_run()))
