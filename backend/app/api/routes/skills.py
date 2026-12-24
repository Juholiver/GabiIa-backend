"""Rotas de Skills (Fase 4).

Expõe APIs para listar e obter detalhes de Skills. As instruções completas
das Skills são conteúdo não confiável e só são retornadas sob demanda.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.skill import SkillDetail, SkillInfo
from app.skills.registry import SkillRegistry

router = APIRouter(tags=["skills"])

registry = SkillRegistry()


@router.get(
    "/skills",
    response_model=list[SkillInfo],
    summary="Listar Skills disponíveis",
    description="Retorna informações públicas (nome, descrição, versão, ferramentas) de todas as Skills válidas.",
)
def list_skills() -> list[SkillInfo]:
    """Lista todas as Skills disponíveis (discovery)."""
    skills_data = registry.list_available()
    return [
        SkillInfo(
            name=s["name"],
            description=s["description"],
            version=s["version"],
            tools=[{"name": t} for t in s.get("tools", [])],
        )
        for s in skills_data
    ]


@router.get(
    "/skills/{name}",
    response_model=SkillDetail,
    summary="Detalhes de uma Skill",
    description="Retorna os detalhes completos de uma Skill, incluindo instruções (conteúdo não confiável).",
)
def get_skill(name: str) -> SkillDetail:
    """Retorna os detalhes de uma Skill específica."""
    try:
        return registry.get_detail(name)
    except KeyError:
        raise HTTPException(
            status_code=404, detail=f"Skill não encontrada: {name}"
        ) from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
