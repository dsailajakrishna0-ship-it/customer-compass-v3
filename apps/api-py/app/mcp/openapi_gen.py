"""Stage E6: generate MCP tool definitions from the API's own OpenAPI document, through an allowlist.

The pattern: an API already describes every operation (path, method, parameters, description) in an
OpenAPI document. Instead of writing one MCP tool by hand per operation, a generator reads that
document and writes the tool definitions. Two rules keep it safe:

1. **An allowlist decides.** Only the operation ids listed in `mcp_openapi_policy.yaml` become tools. A
   new API endpoint is invisible to the model until somebody adds it to the policy, in review.
2. **Reads only.** A listed operation that is not a GET stops the generator. A write must go through a
   hand-written tool with the confirmation step and the audit log, so generation cannot weaken them.

`python -m app.mcp.openapi_gen` rewrites `app/mcp/generated/openapi_tools.json`; with `--check` it exits
1 if that file is out of date (a test runs the same check). The generated file is never edited by hand.
The server that serves it is `app/mcp/openapi_server.py`.
"""

import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

API_DIR = Path(__file__).resolve().parents[2]
POLICY_PATH = API_DIR / "mcp_openapi_policy.yaml"
OUTPUT_PATH = Path(__file__).resolve().parent / "generated" / "openapi_tools.json"

_NAME = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_JSON_TYPES = {"string", "integer", "number", "boolean"}


class PolicyError(ValueError):
    """The policy lists something the generator must not (or cannot) turn into a tool."""


def load_policy(path: Path = POLICY_PATH) -> list[dict[str, str]]:
    data = yaml.safe_load(path.read_text()) or {}
    operations = data.get("operations")
    if not isinstance(operations, list) or not operations:
        raise PolicyError("The policy needs a non-empty `operations` list.")
    return operations


def _parameter_schema(parameter: dict[str, Any]) -> dict[str, Any]:
    schema = dict(parameter.get("schema") or {})
    if (
        "anyOf" in schema
    ):  # an optional parameter: FastAPI writes {anyOf: [{type: X}, {type: null}]}
        kinds = [part for part in schema["anyOf"] if part.get("type") != "null"]
        schema = dict(kinds[0]) if kinds else {}
    kind = schema.get("type")
    if kind not in _JSON_TYPES:
        raise PolicyError(
            f'Parameter "{parameter.get("name")}" has a type the generator does not support: {kind!r}.'
        )
    out: dict[str, Any] = {"type": kind}
    if parameter.get("description"):
        out["description"] = parameter["description"]
    for key in ("minimum", "maximum", "enum"):
        if key in schema:
            out[key] = schema[key]
    return out


def build_definitions(spec: dict[str, Any], policy: list[dict[str, str]]) -> list[dict[str, Any]]:
    """The tool definitions for the allowlisted operations, in policy order (deterministic)."""
    by_id: dict[str, tuple[str, str, dict[str, Any]]] = {}
    for path, item in spec.get("paths", {}).items():
        for method, operation in item.items():
            if isinstance(operation, dict) and operation.get("operationId"):
                by_id[operation["operationId"]] = (method.lower(), path, operation)

    definitions: list[dict[str, Any]] = []
    names: set[str] = set()
    for entry in policy:
        operation_id = entry.get("operation_id", "")
        name = entry.get("name", "")
        if operation_id not in by_id:
            raise PolicyError(f'The policy lists "{operation_id}", which is not in the API.')
        if not _NAME.match(name) or name in names:
            raise PolicyError(f'"{name}" is not a valid, unique tool name.')
        method, path, operation = by_id[operation_id]
        if method != "get":
            raise PolicyError(
                f'"{operation_id}" is a {method.upper()}: only reads can be generated. Writes stay '
                "in the hand-written tools, behind the confirmation step and the audit log."
            )
        names.add(name)

        properties: dict[str, Any] = {}
        required: list[str] = []
        parameters: list[dict[str, str]] = []
        for parameter in operation.get("parameters", []):
            if parameter.get("in") not in ("path", "query"):
                raise PolicyError(f'"{operation_id}" has a {parameter.get("in")} parameter.')
            properties[parameter["name"]] = _parameter_schema(parameter)
            parameters.append({"name": parameter["name"], "in": parameter["in"]})
            if parameter.get("required"):
                required.append(parameter["name"])

        base = (operation.get("description") or operation.get("summary") or "").strip()
        extra = (entry.get("additional_description") or "").strip()
        definitions.append(
            {
                "name": name,
                "description": f"{base} {extra}".strip(),
                "operation_id": operation_id,
                "method": method.upper(),
                "path": path,
                "parameters": parameters,
                "input_schema": {"type": "object", "properties": properties, "required": required},
            }
        )
    return definitions


def render(definitions: list[dict[str, Any]]) -> str:
    """The generated file's text: the same input always gives the same bytes."""
    document = {
        "_generated": "Do not edit. Written by `just mcp-generate` from mcp_openapi_policy.yaml.",
        "tools": definitions,
    }
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def generate() -> str:
    """The text the generated file should contain right now (reads the API's own OpenAPI document)."""
    from app.main import app

    return render(build_definitions(app.openapi(), load_policy()))


def load_generated(path: Path = OUTPUT_PATH) -> list[dict[str, Any]]:
    return json.loads(path.read_text())["tools"]


def main(argv: list[str]) -> int:
    text = generate()
    if "--check" in argv:
        current = OUTPUT_PATH.read_text() if OUTPUT_PATH.exists() else ""
        if current != text:
            print("app/mcp/generated/openapi_tools.json is out of date: run `just mcp-generate`.")
            return 1
        print("app/mcp/generated/openapi_tools.json is up to date.")
        return 0
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(text)
    print(f"Wrote {OUTPUT_PATH.relative_to(API_DIR)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
