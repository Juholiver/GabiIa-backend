"""Logging estruturado (Fase 9).

Usa structlog para emitir logs em formato JSON com redaction de segredos.
Nunca armazena chaves de API, senhas ou tokens nos logs.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

import structlog


def _redact_secrets(_logger: object, _method_name: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """Remove possíveis chaves de API e segredos dos eventos de log.

    Assinatura de processor do structlog: `(logger, method_name, event_dict)`.
    """

    keys_to_redact = [
        "api_key",
        "apikey",
        "apiKey",
        "secret",
        "password",
        "token",
        "nvidia_api_key",
        "news_api_key",
        "web_search_api_key",
        "authorization",
    ]
    redacted = dict(event_dict)
    for key in list(redacted.keys()):
        if any(k in key.lower() for k in keys_to_redact):
            redacted[key] = "[REDACTED]"
    # Também redige valores que parecem chaves ou tokens
    for key, value in list(redacted.items()):
        if isinstance(value, str):
            if any(pattern in value.lower() for pattern in ["sk-", "bearer ", "nvidia_api_key=", "news_api_key="]):
                redacted[key] = "[REDACTED]"
    return redacted


def setup_logging(level: int = 20) -> None:  # 20 = logging.INFO
    """Configura logging estruturado em JSON com redaction de segredos."""
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=level,
    )

    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.format_exc_info,
            _redact_secrets,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
