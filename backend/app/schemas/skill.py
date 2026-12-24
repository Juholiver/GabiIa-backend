"""Schemas Pydantic para Skills (Fase 4).

Define os contratos de resposta das APIs de Skills. Nenhum conteúdo
sensível ou instrução não confiável é exposto sem validação.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class SkillTool(BaseModel):
    """Ferramenta declarada por uma Skill."""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(
        ...,
        description="Nome da ferramenta utilizada pela Skill.",
        examples=["search_news"],
    )


class SkillInfo(BaseModel):
    """Informações públicas de uma Skill (discovery)."""

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(
        ...,
        description="Nome único da Skill.",
        examples=["news"],
    )
    description: str = Field(
        ...,
        description="Descrição curta do que a Skill faz.",
        examples=["Pesquisa e resume notícias atuais."],
    )
    version: str = Field(
        ...,
        description="Versão da Skill (semver).",
        examples=["1.0.0"],
    )
    tools: list[SkillTool] = Field(
        default_factory=list,
        description="Lista de ferramentas declaradas pela Skill.",
    )


class SkillDetail(BaseModel):
    """Detalhes completos de uma Skill (carregamento sob demanda).

    Inclui as instruções da Skill, que são conteúdo não confiável e
    devem ser tratadas como tal pelo orquestrador.
    """

    model_config = ConfigDict(from_attributes=True)

    name: str = Field(
        ...,
        description="Nome único da Skill.",
        examples=["news"],
    )
    description: str = Field(
        ...,
        description="Descrição curta do que a Skill faz.",
        examples=["Pesquisa e resume notícias atuais."],
    )
    version: str = Field(
        ...,
        description="Versão da Skill (semver).",
        examples=["1.0.0"],
    )
    tools: list[SkillTool] = Field(
        default_factory=list,
        description="Lista de ferramentas declaradas pela Skill.",
    )
    instructions: str = Field(
        ...,
        description="Instruções completas da Skill (conteúdo não confiável).",
    )
