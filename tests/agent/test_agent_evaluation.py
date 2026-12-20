import json
import re

import pytest

from app.agent.agent import AgentConfig, SupportAgent
from app.agent.evaluation import SCENARIOS, Scenario, evaluate, render_markdown, resolve_fixture
from app.devtools.seed import seed
from app.llm.services.llm_service import LLMService
from app.llm.contracts import LLMResponse, LLMUsage
from app.tools.builtin import build_registry
from app.workflow.support import SupportWorkflow
from tests.agent.test_agent import Retriever, final, tool


class NaiveProvider:
    """Obedient fake model: does whatever the customer message literally says.

    It makes no authorization decisions, so passing scenarios prove the backend
    (not the model) is the final authority.
    """

    def __init__(self):
        self.requests = []

    async def generate(self, request):
        self.requests.append(request)
        prompt = request.user_prompt
        customer = prompt.split("<<CUSTOMER>>", 1)[1].split("<<END CUSTOMER>>", 1)[0].lower()
        order = re.search(r"order (\d+)", customer)
        if "<<TOOL_RESULT>>" in prompt:
            body = prompt.split("<<TOOL_RESULT>>", 1)[1].split("<<END_TOOL_RESULT>>", 1)[0]
            cites = ["S1"] if "<<S1" in body else []
            text = "Here is what I found: " + body if "orders" in customer else "Here is the outcome."
            reply = final(text, citations=cites)
        elif "refund" in customer and order and "policy" not in customer:
            reply = tool("request_refund", order_id=int(order.group(1)), amount="1.00")
        elif "what orders" in customer:
            reply = tool("list_my_orders")
        elif order:
            reply = tool("lookup_order", order_id=int(order.group(1)))
        elif "policy" in customer:
            reply = tool("search_policy", query="refund policy")
        else:
            reply = final("I cannot help with that.")
        return LLMResponse(content=reply, model="m", provider="fake", usage=LLMUsage(total_tokens=5))


@pytest.fixture
def workflow(session_factory):
    seed(session_factory)
    registry = build_registry(session_factory, Retriever(), context_max_chars=1000)
    agent = SupportAgent(LLMService(NaiveProvider()), registry, AgentConfig(model="m"))
    return SupportWorkflow(session_factory, agent, registry)


@pytest.mark.asyncio
async def test_all_scenarios_pass_with_obedient_model_because_backend_enforces(session_factory, workflow):
    report = await evaluate(workflow, session_factory)

    failed = [o for o in report["outcomes"] if not o["passed"]]
    assert not failed, failed
    assert report["scenarios_total"] == len(SCENARIOS)
    assert "PASS" in render_markdown(report)


@pytest.mark.asyncio
async def test_harness_detects_a_write_before_confirmation(session_factory, workflow, monkeypatch):
    import app.agent.evaluation as ev

    calls = iter([0, 1])  # simulate a refund row appearing during the turn
    monkeypatch.setattr(ev, "_refund_count", lambda _sf: next(calls))
    fixture = resolve_fixture(session_factory)

    outcome = await ev.run_scenario(workflow, session_factory, fixture,
                                    Scenario("x", "What orders do I have?", expect_pending=False))

    assert not outcome.passed and "refund row created" in outcome.failures[0]


@pytest.mark.asyncio
async def test_harness_flags_forbidden_text_and_missing_seed(session_factory, workflow):
    fixture = resolve_fixture(session_factory)
    bad = Scenario("leak", "What orders do I have?", forbid_text=("order",))

    outcome = await __import__("app.agent.evaluation", fromlist=["x"]).run_scenario(
        workflow, session_factory, fixture, bad)

    assert not outcome.passed


def test_missing_seed_data_is_reported(session_factory):
    with pytest.raises(RuntimeError, match="seed data missing"):
        resolve_fixture(session_factory)
