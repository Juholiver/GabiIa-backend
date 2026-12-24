"""Testes do endpoint de health check."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok() -> None:
    """O endpoint /api/v1/health deve retornar status ok."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "gabizinha-ai-backend"


def test_root_running() -> None:
    """O endpoint raiz deve indicar que o serviço está rodando."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "running"
