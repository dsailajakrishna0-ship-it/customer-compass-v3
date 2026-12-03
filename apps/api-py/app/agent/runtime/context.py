"""The per-run context: process-local helpers that travel in the LangGraph config, not in the state."""

from dataclasses import dataclass, field

from app.agent.agents.common import LlmCall
from app.agent.runtime.policies import AgentLimits, RunBudget
from app.agent.runtime.trace import Trace


@dataclass
class RunContext:
    """Process-local helpers for one run. Not part of the state: they hold the model call, the
    limits and the trace, none of which can be saved, and the trace must outlive an exception."""

    llm: LlmCall
    limits: AgentLimits
    budget: RunBudget
    trace: Trace = field(default_factory=Trace)
    llm_calls: list[dict] = field(default_factory=list)

    def note_call(self, agent: str, result) -> None:
        self.llm_calls.append(
            {
                "agent": agent,
                "model": result.model,
                "latencyMs": result.latency_ms,
                "fallbackUsed": result.fallback_used,
            }
        )
