"""Stage 10 execution trace: an inspectable record of every step an agent run
takes (which code step, tool or agent ran, what went in, what came out, how
long it took). It is returned to the UI so a human can see why the system
recommended what it did.
"""

import time
from dataclasses import asdict, dataclass, field
from typing import Literal

from app import tracing
from app.agent.runtime.node_info import current_node

StepKind = Literal["code", "tool", "agent", "gate", "supervisor"]
StepStatus = Literal["ok", "error", "skipped"]

SUMMARY_MAX_CHARS = 300


def _shorten(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= SUMMARY_MAX_CHARS else text[: SUMMARY_MAX_CHARS - 1] + "…"


@dataclass
class TraceStep:
    index: int
    kind: StepKind
    name: str
    input_summary: str
    output_summary: str
    status: StepStatus
    duration_ms: int


@dataclass
class Trace:
    steps: list[TraceStep] = field(default_factory=list)

    def record(
        self,
        kind: StepKind,
        name: str,
        input_summary: str,
        output_summary: str,
        started_at: float,
        status: StepStatus = "ok",
    ) -> TraceStep:
        """`started_at` is a time.monotonic() value taken before the step ran."""
        step = TraceStep(
            index=len(self.steps) + 1,
            kind=kind,
            name=name,
            input_summary=_shorten(input_summary),
            output_summary=_shorten(output_summary),
            status=status,
            duration_ms=int((time.monotonic() - started_at) * 1000),
        )
        self.steps.append(step)
        _emit_span(step)
        return step

    def to_list(self) -> list[dict]:
        return [asdict(step) for step in self.steps]


# How Langfuse labels each kind of step. A "gate" (the human-approval pause) is a plain span.
_OBSERVATION_TYPE = {
    "code": "span",
    "tool": "tool",
    "agent": "agent",
    "gate": "span",
    "supervisor": "agent",
}


def _emit_span(step: TraceStep) -> None:
    """Stage 5.1: the same step, as a span under the run's span, back-dated by its duration. By default
    only sizes and names go out; the shortened summaries only with TRACING_CAPTURE_CONTENT."""
    if not tracing.tracing_active():
        return
    attributes: dict[str, object] = {
        "agent.step.index": step.index,
        "agent.step.kind": step.kind,
        "agent.step.status": step.status,
        "agent.step.input_chars": len(step.input_summary),
        "agent.step.output_chars": len(step.output_summary),
    }
    node = current_node.get()
    if node is not None:  # which node (function, kind, agent role, graph name) the step ran in
        attributes.update(node.span_attributes())
    if tracing.capture_content():
        attributes["langfuse.observation.input"] = step.input_summary
        attributes["langfuse.observation.output"] = step.output_summary
    tracing.record_finished_span(
        step.name,
        _OBSERVATION_TYPE[step.kind],
        step.duration_ms,
        attributes,
        error=step.status == "error",
    )
