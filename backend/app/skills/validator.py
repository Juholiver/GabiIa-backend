"""Validador de frontmatter de Skills (Fase 4).

Valida o frontmatter YAML de arquivos SKILL.md: nome, descrição, versão
e lista de ferramentas. As ferramentas devem estar na allowlist definida
no backend; Skills não podem registrar ferramentas por conta própria.
"""

from __future__ import annotations

from typing import Any

from app.core.config import settings
from app.schemas.skill import SkillInfo, SkillTool


class SkillValidationError(Exception):
    """Erro de validação de Skill."""

    def __init__(self, message: str, skill_name: str | None = None) -> None:
        super().__init__(message)
        self.skill_name = skill_name


def _validate_name(name: Any) -> str:
    if not isinstance(name, str) or not name.strip():
        raise SkillValidationError(
            "O campo 'name' é obrigatório e não pode estar vazio."
        )
    # Permite apenas alfanumérico, underline e hífen (previne path traversal)
    import re

    if not re.match(r"^[a-z0-9_-]+$", name.strip()):
        raise SkillValidationError(
            f"Nome de Skill inválido '{name}'. Use apenas letras minúsculas, "
            "números, underline e hífen."
        )
    return name.strip()


def _validate_description(description: Any) -> str:
    if not isinstance(description, str) or not description.strip():
        raise SkillValidationError(
            "O campo 'description' é obrigatório e não pode estar vazio."
        )
    return description.strip()


def _validate_version(version: Any) -> str:
    if not isinstance(version, str) or not version.strip():
        raise SkillValidationError(
            "O campo 'version' é obrigatório e não pode estar vazio."
        )
    # Formato simples semver: X.Y.Z
    import re

    if not re.match(r"^\d+\.\d+\.\d+$", version.strip()):
        raise SkillValidationError(
            f"Versão inválida '{version}'. Use o formato semver (ex: 1.0.0)."
        )
    return version.strip()


def _validate_tools(tools: Any, allowed_tools: list[str]) -> list[SkillTool]:
    if not isinstance(tools, list):
        raise SkillValidationError("O campo 'tools' deve ser uma lista.")

    result: list[SkillTool] = []
    seen: set[str] = set()

    for tool in tools:
        if not isinstance(tool, str):
            raise SkillValidationError(
                f"Ferramenta inválida: {tool!r}. Deve ser uma string."
            )
        tool = tool.strip()
        if not tool:
            raise SkillValidationError("Ferramenta não pode ser uma string vazia.")
        if tool not in allowed_tools:
            raise SkillValidationError(
                f"Ferramenta '{tool}' não está na allowlist. "
                f"Ferramentas permitidas: {', '.join(sorted(allowed_tools))}."
            )
        if tool in seen:
            raise SkillValidationError(f"Ferramenta duplicada na Skill: '{tool}'.")
        seen.add(tool)
        result.append(SkillTool(name=tool))

    return result


def validate_frontmatter(
    raw: dict[str, Any], skill_name: str | None = None
) -> SkillInfo:
    """Valida o frontmatter de uma Skill e retorna um SkillInfo.

    Args:
        raw: dicionário do frontmatter YAML já parseado.
        skill_name: nome da Skill (usado para mensagens de erro).

    Raises:
        SkillValidationError: se o frontmatter for inválido.
    """
    if not isinstance(raw, dict):
        raise SkillValidationError(
            "O frontmatter deve ser um mapeamento YAML válido.",
            skill_name=skill_name,
        )

    name = _validate_name(raw.get("name"))
    description = _validate_description(raw.get("description"))
    version = _validate_version(raw.get("version"))
    tools = _validate_tools(raw.get("tools", []), settings.allowed_tools_list)

    return SkillInfo(
        name=name,
        description=description,
        version=version,
        tools=tools,
    )
