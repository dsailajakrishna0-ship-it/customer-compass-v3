"""What the graph may contain: the node types and relationships a model is allowed to extract.

A fixed schema keeps the graph small and queryable (an open-ended extraction produces hundreds of one-off
labels). It is the one place that says what "a thing" and "a relation" mean for the CRM sample documents; the
extraction prompt is built from it by `LLMGraphTransformer` (`strict_mode` drops anything outside it).
"""

from __future__ import annotations

ALLOWED_NODES = ["Company", "Person", "Product", "Issue", "Contract"]

# (from, relation, to): the same triple form `LLMGraphTransformer` accepts
ALLOWED_RELATIONSHIPS: list[tuple[str, str, str]] = [
    ("Person", "WORKS_AT", "Company"),
    ("Company", "USES", "Product"),
    ("Company", "HAS_ISSUE", "Issue"),
    ("Person", "RAISED", "Issue"),
    ("Issue", "AFFECTS", "Product"),
    ("Company", "HAS_CONTRACT", "Contract"),
    ("Contract", "COVERS", "Product"),
    ("Person", "DISCUSSED", "Product"),
]

# Added to the transformer's own prompt. Names must be written the way the text writes them, so the same
# thing found in two chunks becomes one node (there is no separate entity-resolution step: ADR 0049).
INSTRUCTIONS = (
    "Use a person's or company's full name exactly as the text writes it; never a pronoun or a role "
    "such as 'the customer'. Name a product, issue or contract with a short noun phrase from the text. "
    "Extract only facts the text states."
)

# the label the store adds to every extracted node, and the label of the source chunk node
ENTITY_LABEL = "__Entity__"
CHUNK_LABEL = "Document"


def chunk_key(source_path: str, chunk_index: int) -> str:
    """The id that ties a graph chunk node to a Qdrant chunk. Qdrant's own point ids are random per ingest, but
    a chunk's file and its number in that file are the same every time the same files are chunked."""
    return f"{source_path}#{chunk_index}"
