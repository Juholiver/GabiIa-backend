"""Configuração de rate limiting (Fase 9).

Configura o slowapi para limitar requisições por IP e por usuário,
prevenindo abuso e ataques de força bruta.
"""

from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address


def get_identifier(request) -> str:
    """Retorna o identificador para rate limiting (IP do cliente)."""
    return get_remote_address(request)


limiter = Limiter(key_func=get_identifier)
