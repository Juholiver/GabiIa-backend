"""Endpoint de text-to-speech (TTS) com a voz Francisca (Edge-TTS).

Expõe GET /api/v1/tts?texto=... devolvendo um MP3 sintetizado pela voz
"pt-BR-FranciscaNeural" do Edge-TTS (serviço da Microsoft que não exige
chave de API). Exige autenticação JWT para proteger a cota do serviço e
não expõe nenhum segredo ao cliente.
"""

from __future__ import annotations

from typing import Annotated

import edge_tts
import structlog
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response

from app.auth.dependencies import get_current_user
from app.core.config import settings
from app.core.rate_limit import limiter

logger = structlog.get_logger(__name__)

router = APIRouter(tags=["tts"])

# Voz da Gabizinha: feminina, natural, em português brasileiro.
VOZ_FRANCISCA = "pt-BR-FranciscaNeural"
TAXA_VOZ = "+5%"  # ligeiramente mais rápida: soa mais natural
PITCH_VOZ = "+10Hz"  # tom mais agudo e gracioso

# Limite de texto por requisição (URL curta no app e síntese rápida).
TEXTO_MAXIMO = 800

# Cache em memória de sínteses recentes (texto -> MP3).
_CACHE_MAXIMO = 32
_cache: dict[str, bytes] = {}

# Timeouts da conexão com o serviço do Edge-TTS (segundos, inteiros —
# o edge-tts 7.x valida com "must be a positive int").
_TIMEOUT_CONEXAO_S = 10
_TIMEOUT_RECEBIMENTO_S = 30

# Tentativas por requisição: a 1ª conexão com o Edge-TTS é intermitentemente
# lenta (cold start), então uma repetição evita 502 desnecessário.
_TENTATIVAS = 2

_MENSAGEM_FALHA = "Não consegui gerar a voz agora. Tente de novo em instantes."


def _responder_audio(audio: bytes) -> Response:
    """Envolve os bytes do MP3 numa resposta com cache privado."""
    return Response(
        content=audio,
        media_type="audio/mpeg",
        headers={"Cache-Control": "private, max-age=86400"},
    )


async def _uma_tentativa(texto: str) -> bytes:
    """Uma síntese completa com o Edge-TTS (voz Francisca)."""
    comunicado = edge_tts.Communicate(
        texto,
        VOZ_FRANCISCA,
        rate=TAXA_VOZ,
        pitch=PITCH_VOZ,
        connect_timeout=_TIMEOUT_CONEXAO_S,
        receive_timeout=_TIMEOUT_RECEBIMENTO_S,
    )
    audio = bytearray()
    async for chunk in comunicado.stream():
        if chunk.get("type") == "audio":
            audio.extend(chunk["data"])
    return bytes(audio)


async def _sintetizar(texto: str) -> bytes:
    """Sintetiza `texto` em MP3, repetindo uma vez se o Edge-TTS falhar."""
    ultimo_erro: Exception | None = None
    for tentativa in range(1, _TENTATIVAS + 1):
        try:
            audio = await _uma_tentativa(texto)
        except Exception as exc:  # noqa: BLE001 -- qualquer falha do Edge-TTS vira nova tentativa
            ultimo_erro = exc
            logger.warning("tts_tentativa_falhou", tentativa=tentativa, erro=str(exc))
            continue
        if audio:
            return audio
        ultimo_erro = RuntimeError("Edge-TTS devolveu áudio vazio")
        logger.warning("tts_tentativa_vazia", tentativa=tentativa)
    if ultimo_erro is None:
        ultimo_erro = RuntimeError("falha desconhecida no TTS")
    raise ultimo_erro


@router.get(
    "/tts",
    summary="Sintetiza a fala da Gabizinha (voz Francisca)",
    description=(
        "Devolve um arquivo MP3 com o `texto` falado pela voz Francisca "
        f"(Edge-TTS, pt-BR). Exige JWT e limita o texto a {TEXTO_MAXIMO} caracteres."
    ),
)
@limiter.limit(settings.RATE_LIMIT)
async def sintetizar_fala(
    request: Request,
    texto: Annotated[
        str,
        Query(min_length=1, max_length=TEXTO_MAXIMO, description="Texto para a Gabizinha falar"),
    ],
    user_id: Annotated[str, Depends(get_current_user)],
) -> Response:
    """Devolve o áudio MP3 de `texto` falado pela voz Francisca."""
    cacheado = _cache.get(texto)
    if cacheado is not None:
        return _responder_audio(cacheado)

    try:
        audio = await _sintetizar(texto)
    except Exception as exc:
        # Qualquer falha do Edge-TTS (rede, serviço fora do ar) vira 502 amigável.
        logger.error("tts_falhou", erro=str(exc), tipo=type(exc).__name__)
        raise HTTPException(status_code=502, detail=_MENSAGEM_FALHA) from exc

    if not audio:
        logger.error("tts_audio_vazio")
        raise HTTPException(status_code=502, detail=_MENSAGEM_FALHA)

    if len(_cache) >= _CACHE_MAXIMO:
        _cache.clear()
    _cache[texto] = audio
    return _responder_audio(audio)
