"""Helpers the account-review and supervised nodes share (not nodes themselves)."""

from dataclasses import asdict

from langchain_core.runnables import RunnableConfig

from app.agent.runtime.context import RunContext
from app.agent.workflow.state import AgentState
from app.guardrails.prompt_guard import (
    UNTRUSTED_CONTEXT_INSTRUCTION,
    GuardFinding,
    scan_and_neutralize,
    wrap_untrusted_context,
)


def ctx_of(config: RunnableConfig) -> RunContext:
    return config["configurable"]["ctx"]


def finding_dict(finding: GuardFinding, location: str | None = None) -> dict:
    data = asdict(finding)
    if location is not None:
        data["location"] = location
    return data


def finding_from(data: dict) -> GuardFinding:
    return GuardFinding(
        neutralized_text=data["neutralized_text"],
        matched_patterns=list(data["matched_patterns"]),
        matched_snippets=list(data["matched_snippets"]),
    )


def add_item(
    items: list[dict], findings: list[dict], source: str, text: str, location: str, scan: bool
) -> None:
    """Adds one labelled evidence item (E1, E2, ...). Items that came from stored text are
    scanned and neutralized before any agent sees them."""
    if scan:
        finding = scan_and_neutralize(text)
        text = finding.neutralized_text
        if finding.matched_patterns:
            findings.append(finding_dict(finding, location))
    items.append({"label": f"E{len(items) + 1}", "source": source, "text": text})


def evidence_text(items: list[dict]) -> str:
    lines = "".join(f"{i['label']} [{i['source']}] {i['text']}\n" for i in items)
    return UNTRUSTED_CONTEXT_INSTRUCTION + "\n" + wrap_untrusted_context(lines.strip())


def company_of(state: AgentState) -> dict:
    """The company the run is about. Every node after `classify` runs only when one was found."""
    company = state["company"]
    assert company is not None
    return company
