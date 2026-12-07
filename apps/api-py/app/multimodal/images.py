"""Finding and reading image files, with the limits that keep an untrusted picture from doing harm.

An image (or a PDF page that is only a picture) is data from outside: it can be huge, it can lie about its type,
and it can carry text meant to give orders to whatever reads it. This module is the plain-code part of handling
that, and none of it needs a model:

- only `.png`, `.jpg`, `.jpeg` and `.pdf` files are read, and a file bigger than `IMAGE_MAX_BYTES` is refused;
- the real format is read from the bytes (Pillow), never from the file name, and only PNG and JPEG are accepted;
- a picture with more than `MAX_PIXELS` pixels is refused (a decompression bomb is a small file with a huge canvas);
- a PDF is read with `pypdfium2` (already a dependency for text PDFs) one page at a time, at most `IMAGE_MAX_PAGES`
  pages, each page drawn as a PNG;
- a path that came out of the index (a chunk's `source_path`) is only opened if it is inside the images folder.

The title and company of an image sit in a small sidecar file next to it, `<name>.meta.yaml`, the same convention as
the PDF, Word and Excel documents (`app/rag/parse.py`).
"""

from __future__ import annotations

import base64
import io
import logging
from dataclasses import dataclass
from pathlib import Path

import yaml
from PIL import Image

from app.config import get_settings

logger = logging.getLogger("app.multimodal.images")

SUPPORTED_SUFFIXES = {".png", ".jpg", ".jpeg", ".pdf"}
SIDECAR_SUFFIX = ".meta.yaml"
MAX_PIXELS = 25_000_000
PDF_SCALE = 1.5  # a PDF page is drawn at 1.5x (about 108 dpi): readable text, a modest file
_MIME = {"PNG": "image/png", "JPEG": "image/jpeg"}


class ImageRejected(ValueError):
    """A file the layer will not read (too big, not a real PNG or JPEG, outside the folder). The message says why,
    never what is in the file."""


@dataclass(frozen=True)
class ImageSource:
    """One picture to caption: a PNG or JPEG file, or one page of a PDF."""

    source_path: str  # relative to the repository root, for example sample-data/images/chart.png
    title: str
    company_name: str | None
    path: Path
    page: int | None = None  # PDF page, counting from 1; None for a PNG or JPEG


@dataclass(frozen=True)
class LoadedImage:
    data: bytes
    mime: str

    def data_url(self) -> str:
        return f"data:{self.mime};base64,{base64.b64encode(self.data).decode('ascii')}"


def images_dir() -> Path:
    override = get_settings().images_dir
    if override:
        return override
    # apps/api-py/app/multimodal/images.py -> repository root -> sample-data/images
    return Path(__file__).resolve().parents[4] / "sample-data" / "images"


def root_of(directory: Path) -> Path:
    """The folder `source_path` is relative to: two levels above the images folder (the repository root)."""
    parents = directory.resolve().parents
    return parents[1] if len(parents) > 1 else parents[0]


def _sidecar(path: Path) -> dict:
    sidecar = path.with_name(f"{path.stem}{SIDECAR_SUFFIX}")
    if not sidecar.is_file():
        return {}
    data = yaml.safe_load(sidecar.read_text(encoding="utf-8")) or {}
    return data if isinstance(data, dict) else {}


def _pdf_pages(path: Path) -> int:
    import pypdfium2 as pdfium

    document = pdfium.PdfDocument(path)
    try:
        return len(document)
    finally:
        document.close()


def list_images(directory: Path | None = None) -> list[ImageSource]:
    """Every picture in one folder (not its subfolders), in file-name order. A PDF gives one source per page, up to
    `IMAGE_MAX_PAGES` pages."""
    directory = (directory or images_dir()).resolve()
    if not directory.is_dir():
        raise FileNotFoundError(f"Could not find the images folder {directory}.")
    root = root_of(directory)
    max_pages = get_settings().image_max_pages
    found: list[ImageSource] = []
    for path in sorted(p for p in directory.iterdir() if p.is_file()):
        if path.name.endswith(SIDECAR_SUFFIX) or path.suffix.lower() not in SUPPORTED_SUFFIXES:
            continue
        meta = _sidecar(path)
        title = str(meta.get("title") or path.stem)
        company = meta.get("company")
        company = company if isinstance(company, str) else None
        relative = str(path.relative_to(root))
        if path.suffix.lower() == ".pdf":
            pages = min(_pdf_pages(path), max_pages)
            found += [
                ImageSource(relative, title, company, path, page) for page in range(1, pages + 1)
            ]
        else:
            found.append(ImageSource(relative, title, company, path))
    return found


def read_pixels(source: ImageSource) -> LoadedImage:
    """The bytes to send to a vision model: a checked PNG or JPEG, or a PDF page drawn as a PNG."""
    limit = get_settings().image_max_bytes
    size = source.path.stat().st_size
    if size > limit:
        raise ImageRejected(
            f"{source.path.name} is {size} bytes; the limit is {limit} (IMAGE_MAX_BYTES)."
        )
    if source.path.suffix.lower() == ".pdf":
        loaded = _draw_pdf_page(source)
    else:
        loaded = _check_picture(source.path.read_bytes(), source.path.name)
    if len(loaded.data) > limit:
        raise ImageRejected(
            f"{source.path.name} gives {len(loaded.data)} bytes of picture; the limit is {limit}."
        )
    return loaded


def _check_picture(data: bytes, name: str) -> LoadedImage:
    try:
        with Image.open(io.BytesIO(data)) as picture:
            picture_format = picture.format or ""
            width, height = picture.size  # read from the header: nothing is decoded yet
            if picture_format not in _MIME:
                raise ImageRejected(
                    f"{name} is not a PNG or JPEG picture (found {picture_format or 'unknown'})."
                )
            if width * height > MAX_PIXELS:
                raise ImageRejected(
                    f"{name} is {width}x{height} pixels; the limit is {MAX_PIXELS} pixels."
                )
            picture.verify()  # a broken or truncated file fails here
    except ImageRejected:
        raise
    except Exception as exc:  # noqa: BLE001 - whatever Pillow raises, the file is not a usable picture
        raise ImageRejected(
            f"{name} could not be read as a picture ({type(exc).__name__})."
        ) from exc
    return LoadedImage(data, _MIME[picture_format])


def _draw_pdf_page(source: ImageSource) -> LoadedImage:
    import pypdfium2 as pdfium

    if source.page is None:
        raise ImageRejected(f"{source.path.name}: a PDF is read one page at a time.")
    try:
        document = pdfium.PdfDocument(source.path)
        try:
            bitmap = document[source.page - 1].render(scale=PDF_SCALE)
            picture = bitmap.to_pil()
        finally:
            document.close()
    except Exception as exc:  # noqa: BLE001 - a damaged PDF is refused, not fatal for the batch
        raise ImageRejected(
            f"{source.path.name} page {source.page} could not be drawn ({type(exc).__name__})."
        ) from exc
    if picture.width * picture.height > MAX_PIXELS:
        raise ImageRejected(f"{source.path.name} page {source.page} is too large to read.")
    buffer = io.BytesIO()
    picture.save(buffer, format="PNG")
    return LoadedImage(buffer.getvalue(), "image/png")


def resolve_source(source_path: str, page: int | None = None) -> ImageSource | None:
    """The picture a retrieved chunk came from, or None. The path comes out of the index (and so, in the end, from
    a file name), so it is only opened if it is a supported picture INSIDE the images folder."""
    directory = images_dir().resolve()
    candidate = (root_of(directory) / source_path).resolve()
    if not candidate.is_relative_to(directory) or not candidate.is_file():
        return None
    if candidate.suffix.lower() not in SUPPORTED_SUFFIXES:
        return None
    meta = _sidecar(candidate)
    company = meta.get("company")
    return ImageSource(
        source_path=source_path,
        title=str(meta.get("title") or candidate.stem),
        company_name=company if isinstance(company, str) else None,
        path=candidate,
        page=page,
    )
