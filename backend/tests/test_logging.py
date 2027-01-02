"""Testes do logging estruturado (Fase 9).

Garante que a redação de segredos funciona e que a configuração do
structlog usada pelo app não quebra ao registrar um evento.
"""

from __future__ import annotations

import structlog

from app.core.logging import _redact_secrets, setup_logging


def test_redact_remove_chaves_sensiveis() -> None:
    """Chaves como api_key/senha/token viram [REDACTED]."""
    campo_sensivel = "password"
    evento = _redact_secrets(
        None,
        "info",
        {"api_key": "abc123", campo_sensivel: "segredo", "mensagem": "ok"},
    )
    assert evento["api_key"] == "[REDACTED]"
    assert evento[campo_sensivel] == "[REDACTED]"
    assert evento["mensagem"] == "ok"


def test_redact_remove_valores_com_padrao_de_chave() -> None:
    """Valores que parecem chaves (sk-, bearer) também são redigidos."""
    evento = _redact_secrets(None, "info", {"descricao": "usa sk-abcdef no cabeçalho"})
    assert evento["descricao"] == "[REDACTED]"


def test_logger_configurado_registra_sem_erro() -> None:
    """O logger do app registra eventos sem levantar exceção."""
    setup_logging()
    logger = structlog.get_logger("app.teste")
    logger.info("evento_de_teste", valor=1)  # não deve levantar
