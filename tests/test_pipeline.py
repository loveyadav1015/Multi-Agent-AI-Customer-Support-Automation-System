from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_frontend_served():
    res = client.get("/")
    assert res.status_code == 200
    assert "Multi-Agent AI Support System" in res.text


def test_analyze_ticket_end_to_end():
    res = client.post(
        "/analyze-ticket",
        json={"ticket": "Payment gateway fails with SSL handshake error during checkout."},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["department"] == "Security / Payment Team"
    assert data["priority"] in {"critical", "high", "medium", "low"}
    assert "estimated_resolution_time" in data
    assert "ai_resolution" in data
    assert isinstance(data["traces"], list)
    assert len(data["traces"]) == 5
