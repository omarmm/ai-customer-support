import time
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.auth import InvalidToken, issue_token, verify_token
from app.api.support import dev_router, router
from app.agent.agent import AgentConfig, SupportAgent
from app.devtools.seed import seed
from app.llm.services.llm_service import LLMService
from app.tools.builtin import build_registry
from app.workflow.support import SupportWorkflow
from tests.agent.test_agent import Retriever, ScriptedProvider, final, tool

SECRET = "s" * 40


def test_token_roundtrip_and_tamper_detection():
    token = issue_token(7, SECRET, 60)

    assert verify_token(token, SECRET) == 7
    head, body, sig = token.split(".")
    forged = issue_token(8, "other" * 10, 60).split(".")[1]
    for bad in (f"{head}.{forged}.{sig}", token + "x", "garbage", "", "v1..", f"v2.{body}.{sig}"):
        with pytest.raises(InvalidToken):
            verify_token(bad, SECRET)
    with pytest.raises(InvalidToken):
        verify_token(token, "different-secret" * 3)


def test_expired_token_rejected():
    token = issue_token(7, SECRET, 60, now=time.time() - 120)

    with pytest.raises(InvalidToken):
        verify_token(token, SECRET)


@pytest.mark.parametrize("customer_id", [0, -1, True, "1"])
def test_cannot_issue_for_invalid_subject(customer_id):
    with pytest.raises(ValueError):
        issue_token(customer_id, SECRET, 60)


def make_client(session_factory, replies, secret=SECRET, env="local"):
    provider = ScriptedProvider(replies)
    registry = build_registry(session_factory, Retriever(), context_max_chars=1000)
    agent = SupportAgent(LLMService(provider), registry, AgentConfig(model="m"))
    app = FastAPI()
    app.state.settings = SimpleNamespace(auth_secret=secret, auth_token_ttl_seconds=600, app_env=env)
    app.state.session_factory = session_factory
    app.state.support_workflow = SupportWorkflow(session_factory, agent, registry)
    app.include_router(router)
    if env == "local":
        app.include_router(dev_router)
    return TestClient(app), provider


def auth(customer_id=1):
    return {"Authorization": "Bearer " + issue_token(customer_id, SECRET, 600)}


BODY = {"conversation_id": "c1", "message_id": "m1", "text": "hello"}


def test_requires_bearer_token(session_factory):
    client, _ = make_client(session_factory, [final("x")])

    assert client.post("/v1/support/messages", json=BODY).status_code == 401
    assert client.post("/v1/support/messages", json=BODY, headers={"Authorization": "Bearer nope"}).status_code == 401
    assert client.post("/v1/support/messages", json=BODY, headers={"Authorization": "Basic abc"}).status_code == 401


def test_unconfigured_secret_is_503_not_open(session_factory):
    client, _ = make_client(session_factory, [final("x")], secret=None)

    assert client.post("/v1/support/messages", json=BODY, headers=auth()).status_code == 503


def test_message_roundtrip_and_correlation_header(session_factory):
    client, _ = make_client(session_factory, [final("Hi there")])

    res = client.post("/v1/support/messages", json=BODY, headers={**auth(), "X-Correlation-ID": "req-42"})

    assert res.status_code == 200
    assert res.json()["text"] == "Hi there" and res.json()["correlation_id"] == "req-42"


def test_unsafe_correlation_header_is_replaced(session_factory):
    client, _ = make_client(session_factory, [final("ok")])

    res = client.post("/v1/support/messages", json=BODY, headers={**auth(), "X-Correlation-ID": "bad id\n!"})

    assert res.json()["correlation_id"] != "bad id\n!"


def test_identity_comes_only_from_token_not_body(session_factory):
    client, provider = make_client(session_factory, [tool("list_my_orders"), final("done")])

    res = client.post("/v1/support/messages", json={**BODY, "customer_id": 2}, headers=auth(1))

    assert res.status_code == 422  # unknown body field rejected

    res = client.post("/v1/support/messages", json=BODY, headers=auth(1))
    assert res.status_code == 200
    assert '"order_id": 20' not in provider.requests[1].user_prompt


def test_invalid_message_is_422(session_factory):
    client, _ = make_client(session_factory, [final("x")])

    res = client.post("/v1/support/messages", json={**BODY, "text": "   "}, headers=auth())

    assert res.status_code == 422


def test_full_refund_flow_over_http(session_factory):
    client, _ = make_client(session_factory, [tool("request_refund", order_id=10, amount="20.00")])

    proposal = client.post("/v1/support/messages", json=BODY, headers=auth()).json()
    token = proposal["pending_confirmation"]["token"]
    done = client.post(
        "/v1/support/messages",
        json={"conversation_id": "c1", "message_id": "m2", "text": "", "confirmation_token": token},
        headers=auth(),
    ).json()

    assert "submitted" in done["text"]


def test_dev_token_and_demo_only_in_local(session_factory):
    local, _ = make_client(session_factory, [final("x")], env="local")
    prod, _ = make_client(session_factory, [final("x")], env="production")

    ok = local.post("/v1/dev/token", json={"email": "a@example.com"})
    assert ok.status_code == 200 and ok.json()["customer_id"] == 1
    assert local.post("/v1/dev/token", json={"email": "nobody@example.com"}).status_code == 404
    assert "AI Customer Support" in local.get("/demo").text
    assert prod.post("/v1/dev/token", json={"email": "a@example.com"}).status_code == 404
    assert prod.get("/demo").status_code == 404


def test_minted_token_works_end_to_end(session_factory):
    client, _ = make_client(session_factory, [final("welcome")])
    token = client.post("/v1/dev/token", json={"email": "b@example.com"}).json()["token"]

    res = client.post("/v1/support/messages", json=BODY, headers={"Authorization": f"Bearer {token}"})

    assert res.status_code == 200


def test_seed_is_idempotent(session_factory):
    from sqlalchemy import select
    from app.domain.models.customer import Customer

    first = seed(session_factory)
    second = seed(session_factory)

    assert first == ["alice@example.com", "bob@example.com"]
    assert second == []
    with session_factory() as s:
        assert len(s.execute(select(Customer)).scalars().all()) == 4  # 2 fixture + 2 seeded


def test_demo_page_has_model_switcher_and_timing(session_factory):
    client, _ = make_client(session_factory, [])

    page = client.get("/demo").text

    assert 'id="model"' in page and "/v1/dev/model" in page and "performance.now()" in page
