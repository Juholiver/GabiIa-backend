"""Testes do endpoint de TTS (voz Francisca via Edge-TTS).

O Edge-TTS é mockado: nenhum acesso à rede é feito nos testes. A
autenticação JWT é simulada com override da dependência get_current_user.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.api.routes import tts
from app.auth.dependencies import get_current_user
from app.core.config import settings
from app.core.rate_limit import limiter
from app.main import app

client = TestClient(app)

_TEXTO = "Oi, Gabizinha! Tudo bem com você?"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _stream_falsa() -> AsyncIterator[dict[str, object]]:
    """Stream falso do edge-tts: dois fragmentos de MP3 e um evento de palavra."""
    yield {"type": "audio", "data": b"ID3-fake"}
    yield {"type": "WordBoundary", "text": "oi"}
    yield {"type": "audio", "data": b"-fim"}


def _override_get_current_user(user_id: str = "test-user-1") -> None:
    app.dependency_overrides[get_current_user] = lambda: user_id


def _clear_overrides() -> None:
    app.dependency_overrides.clear()


def _limpar_estado() -> None:
    """Zera cache e rate limit (usado antes e depois de cada teste)."""
    limiter.reset()
    tts._cache.clear()


@pytest.fixture(autouse=True)
def _isolamento() -> Iterator[None]:
    """Isola cada teste: sem overrides, cache ou contadores vazios."""
    _clear_overrides()
    _limpar_estado()
    yield
    _clear_overrides()
    _limpar_estado()


# ---------------------------------------------------------------------------
# Validação e autenticação
# ---------------------------------------------------------------------------


def test_tts_sem_token_retorna_401() -> None:
    """Requisição sem token JWT deve retornar 401."""
    response = client.get("/api/v1/tts", params={"texto": _TEXTO})
    assert response.status_code == 401


def test_tts_texto_vazio_retorna_422() -> None:
    """Texto vazio falha na validação do Query (min_length=1)."""
    _override_get_current_user()
    response = client.get("/api/v1/tts", params={"texto": ""})
    assert response.status_code == 422


def test_tts_texto_longo_retorna_422() -> None:
    """Texto acima do limite falha na validação do Query (max_length)."""
    _override_get_current_user()
    response = client.get("/api/v1/tts", params={"texto": "a" * (tts.TEXTO_MAXIMO + 1)})
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Síntese
# ---------------------------------------------------------------------------


def test_tts_devolve_mp3_com_voz_francisca() -> None:
    """O endpoint devolve audio/mpeg com a voz Francisca e os parâmetros corretos."""
    _override_get_current_user()
    try:
        with patch("app.api.routes.tts.edge_tts.Communicate") as mock_cls:
            mock_cls.return_value.stream.side_effect = _stream_falsa
            response = client.get("/api/v1/tts", params={"texto": _TEXTO})
    finally:
        _clear_overrides()

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/mpeg"
    assert response.content == b"ID3-fake-fim"

    mock_cls.assert_called_once()
    args, kwargs = mock_cls.call_args
    assert args[0] == _TEXTO
    assert args[1] == tts.VOZ_FRANCISCA
    assert kwargs["rate"] == tts.TAXA_VOZ
    assert kwargs["pitch"] == tts.PITCH_VOZ
    # O edge-tts 7.x exige timeouts inteiros ("must be a positive int").
    assert isinstance(kwargs["connect_timeout"], int)
    assert isinstance(kwargs["receive_timeout"], int)


def test_tts_cacheia_texto_repetido() -> None:
    """Texto repetido é servido do cache sem chamar o Edge-TTS de novo."""
    _override_get_current_user()
    try:
        with patch("app.api.routes.tts.edge_tts.Communicate") as mock_cls:
            mock_cls.return_value.stream.side_effect = _stream_falsa
            primeira = client.get("/api/v1/tts", params={"texto": _TEXTO})
            segunda = client.get("/api/v1/tts", params={"texto": _TEXTO})
    finally:
        _clear_overrides()

    assert primeira.status_code == 200
    assert segunda.status_code == 200
    assert primeira.content == segunda.content
    mock_cls.assert_called_once()


def test_tts_erro_no_edge_retorna_502_amigavel() -> None:
    """Falha do Edge-TTS vira 502 com mensagem amigável em pt-BR."""
    _override_get_current_user()
    try:
        with patch("app.api.routes.tts.edge_tts.Communicate") as mock_cls:
            mock_cls.return_value.stream.side_effect = RuntimeError("serviço indisponível")
            response = client.get("/api/v1/tts", params={"texto": _TEXTO})
    finally:
        _clear_overrides()

    assert response.status_code == 502
    detail = response.json()["detail"]
    assert "voz" in detail.lower()
    assert "Tente de novo" in detail


# ---------------------------------------------------------------------------
# Rate limit
# ---------------------------------------------------------------------------


def test_tts_acima_do_limite_retorna_429() -> None:
    """Acima de RATE_LIMIT por minuto, o endpoint responde 429."""
    _override_get_current_user()
    try:
        with patch("app.api.routes.tts.edge_tts.Communicate") as mock_cls:
            mock_cls.return_value.stream.side_effect = _stream_falsa
            limite = int(settings.RATE_LIMIT.split("/")[0])
            statuses = [client.get("/api/v1/tts", params={"texto": _TEXTO}).status_code for _ in range(limite + 1)]
    finally:
        _clear_overrides()

    assert all(code == 200 for code in statuses[:-1])
    assert statuses[-1] == 429
