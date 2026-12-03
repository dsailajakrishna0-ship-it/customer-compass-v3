"""Every node run says which node it is, in logs and spans only (ADR 0048). The API response and the trace
the user sees are unchanged: they are covered by the contract tests and by the trace tests."""

import logging

import pytest
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from app import tracing
from app.agent.runtime.policies import AgentLimits
from app.agent.workflow.runs import account_review_run as workflow
from tests.agent_internals.test_agent_workflow import (  # noqa: F401 - fixtures
    ANALYST_OK,
    APPROVE,
    fake_dependencies,
    memory_checkpointer,
)
from tests.fakes import FakeAgentModel

ASK = "Analyze Acme Fabrication and recommend a next action"


@pytest.fixture
def spans():
    exporter = InMemorySpanExporter()
    tracing.install(exporter)
    yield exporter
    tracing.shutdown_tracing()


def node_lines(caplog) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name == "app.agent.node"]


@pytest.mark.asyncio
async def test_each_node_run_writes_one_log_line_that_names_the_node(caplog):
    caplog.set_level(logging.INFO, logger="app.agent.node")

    await workflow.run_account_review(ASK, FakeAgentModel(ANALYST_OK, [APPROVE]), AgentLimits())

    lines = node_lines(caplog)
    analyze = next(line for line in lines if "node_function=analyze_node" in line)
    assert "node_kind=agent agent_role=analyst graph_node=analyze status=ok" in analyze
    classify = next(line for line in lines if "node_function=classify_node" in line)
    assert "node_kind=plain agent_role=- graph_node=classify status=ok" in classify
    gate = next(line for line in lines if "node_function=human_approval_node" in line)
    assert "status=paused" in gate  # the approval gate is a pause, not an error


@pytest.mark.asyncio
async def test_step_spans_carry_the_node_attributes(spans):
    await workflow.run_account_review(ASK, FakeAgentModel(ANALYST_OK, [APPROVE]), AgentLimits())

    steps = {s.name: s for s in spans.get_finished_spans() if s.name != "agent.run"}
    analyst = steps["Analyst agent"].attributes
    assert analyst["agent.node.function"] == "analyze_node"
    assert analyst["agent.node.kind"] == "agent"
    assert analyst["agent.node.agent_role"] == "analyst"
    assert analyst["agent.node.graph_name"] == "analyze"
    assert steps["get_company_summary"].attributes["agent.node.kind"] == "plain"
    assert "agent.node.agent_role" not in steps["get_company_summary"].attributes


@pytest.mark.asyncio
async def test_the_trace_the_user_sees_has_no_node_fields():
    result = await workflow.run_account_review(
        ASK, FakeAgentModel(ANALYST_OK, [APPROVE]), AgentLimits()
    )

    assert all(
        set(step)
        == {"index", "kind", "name", "input_summary", "output_summary", "status", "duration_ms"}
        for step in result["trace"]
    )
