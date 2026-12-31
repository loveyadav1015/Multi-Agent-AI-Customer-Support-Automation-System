import sys
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


@pytest.fixture
def isolated_env(monkeypatch):
    """Ensure tests never make live LLM API calls."""
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_frontend_served():
    res = client.get("/")
    assert res.status_code == 200
    assert "Multi-Agent AI Support System" in res.text


def test_analyze_ticket_end_to_end(isolated_env, monkeypatch):
    fake_retriever = SimpleNamespace(
        retrieve_similar_tickets=lambda ticket: [
            SimpleNamespace(page_content="Historical SSL handshake fix.")
        ]
    )
    monkeypatch.setitem(sys.modules, "rag.retriever", fake_retriever)

    res = client.post(
        "/analyze-ticket",
        json={"ticket": "Payment gateway fails with SSL handshake error during checkout."},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["department"] == "Security / Payment Team"
    assert data["priority"] == "critical"
    assert "SSL" in data["ai_resolution"]

    traces = {t["agent"]: t for t in data["traces"]}
    expected_agents = [
        "summarizer_agent",
        "routing_agent",
        "prediction_agent",
        "rag_retriever",
        "response_agent",
    ]
    assert list(traces.keys()) == expected_agents
    for agent in expected_agents:
        assert traces[agent]["status"] == "ok"


def test_analyze_ticket_rag_failure(isolated_env, monkeypatch):
    def _boom(_ticket):
        raise RuntimeError("FAISS index missing")

    monkeypatch.setitem(
        sys.modules,
        "rag.retriever",
        SimpleNamespace(retrieve_similar_tickets=_boom),
    )

    res = client.post(
        "/analyze-ticket",
        json={"ticket": "The service is down and users cannot log in."},
    )
    assert res.status_code == 200
    data = res.json()
    traces = {t["agent"]: t for t in data["traces"]}
    assert traces["rag_retriever"]["status"] == "error"
    assert traces["response_agent"]["status"] == "ok"
    assert data["similar_tickets"] == []


def test_analyze_ticket_response_failure(isolated_env, monkeypatch):
    monkeypatch.setitem(
        sys.modules,
        "rag.retriever",
        SimpleNamespace(retrieve_similar_tickets=lambda _t: []),
    )
    monkeypatch.setattr(
        "agents.master_agent.generate_response_with_meta",
        lambda _t, _r: (_ for _ in ()).throw(RuntimeError("Response generation failed")),
    )

    res = client.post(
        "/analyze-ticket",
        json={"ticket": "Unable to install application on Windows 11."},
    )
    assert res.status_code == 200
    data = res.json()
    traces = {t["agent"]: t for t in data["traces"]}
    assert traces["response_agent"]["status"] == "error"
    assert "manually" in data["ai_resolution"]
