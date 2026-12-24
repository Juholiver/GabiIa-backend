"""Configuração de logging da aplicação.

Emite logs para stdout em formato simples, sem segredos nem stack traces internos
detalhados nas respostas ao cliente.
"""

import logging
import sys


def setup_logging(level: int = logging.INFO) -> None:
    """Configura o logging raiz da aplicação."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
    )
