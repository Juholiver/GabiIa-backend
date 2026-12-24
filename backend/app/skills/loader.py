"""Loader de Skills (Fase 4).

Lê arquivos SKILL.md de diretórios autorizados, valida o frontmatter YAML
e previne path traversal ao carregar arquivos.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from app.core.config import settings
from app.schemas.skill import SkillDetail
from app.skills.validator import SkillValidationError, validate_frontmatter


class SkillLoadError(Exception):
    """Erro ao carregar uma Skill."""

    def __init__(self, message: str, skill_name: str | None = None) -> None:
        super().__init__(message)
        self.skill_name = skill_name


def _is_path_safe(base_dir: Path, target_path: Path) -> bool:
    """Verifica se target_path está dentro de base_dir (previne path traversal)."""
    try:
        target_path.resolve().relative_to(base_dir.resolve())
        return True
    except ValueError:
        return False


def _parse_frontmatter(content: str) -> tuple[dict[str, Any], str]:
    """Extrai frontmatter YAML e o corpo do arquivo SKILL.md.

    Retorna (frontmatter_dict, instructions_body).
    """
    if not content.startswith("---\n"):
        return {}, content

    # Encontra o segundo --- que fecha o frontmatter
    end_marker = content.find("\n---\n", 4)
    if end_marker == -1:
        # Sem fechamento válido, trata todo o conteúdo como body
        return {}, content

    frontmatter_raw = content[4:end_marker]
    body = content[end_marker + 5 :]  # pular "\n---\n"

    try:
        frontmatter = yaml.safe_load(frontmatter_raw) or {}
    except yaml.YAMLError as exc:
        raise SkillLoadError(f"Frontmatter YAML inválido: {exc}") from exc

    if not isinstance(frontmatter, dict):
        raise SkillLoadError("O frontmatter deve ser um mapeamento YAML.")

    return frontmatter, body.strip()


def load_skill(skill_name: str, skills_dir: str | None = None) -> SkillDetail:
    """Carrega uma Skill pelo nome.

    Args:
        skill_name: nome da Skill (ex: "news").
        skills_dir: diretório raiz das Skills. Se omitido, usa settings.SKILLS_DIR.

    Returns:
        SkillDetail com frontmatter validado e instruções.

    Raises:
        SkillLoadError: se a Skill não for encontrada, houver path traversal
            ou o frontmatter for inválido.
    """
    base_dir = Path(skills_dir or settings.SKILLS_DIR).resolve()

    # Nome da skill já validado pelo padrão [a-z0-9_-]+, mas fazemos uma
    # verificação adicional para prevenir path traversal.
    import re

    if not re.match(r"^[a-z0-9_-]+$", skill_name):
        raise SkillLoadError(f"Nome de Skill inválido: {skill_name!r}")

    skill_dir = base_dir / skill_name
    skill_file = skill_dir / "SKILL.md"

    # Previne path traversal
    if not _is_path_safe(base_dir, skill_file):
        raise SkillLoadError(
            f"Caminho de Skill não permitido (path traversal): {skill_name}",
            skill_name=skill_name,
        )

    if not skill_file.is_file():
        raise SkillLoadError(
            f"Skill não encontrada: {skill_name}",
            skill_name=skill_name,
        )

    try:
        content = skill_file.read_text(encoding="utf-8")
    except OSError as exc:
        raise SkillLoadError(
            f"Erro ao ler Skill '{skill_name}': {exc}",
            skill_name=skill_name,
        ) from exc

    frontmatter, body = _parse_frontmatter(content)

    try:
        info = validate_frontmatter(frontmatter, skill_name=skill_name)
    except SkillValidationError as exc:
        raise SkillLoadError(str(exc), skill_name=skill_name) from exc

    if not body:
        raise SkillLoadError(
            f"Skill '{skill_name}' não contém instruções.",
            skill_name=skill_name,
        )

    return SkillDetail(
        name=info.name,
        description=info.description,
        version=info.version,
        tools=info.tools,
        instructions=body,
    )


def list_skills(skills_dir: str | None = None) -> list[dict[str, Any]]:
    """Lista todas as Skills válidas encontradas no diretório.

    Returns apenas informações públicas (nome, descrição, versão, tools)
    — não inclui as instruções completas (conteúdo não confiável).

    Args:
        skills_dir: diretório raiz das Skills. Se omitido, usa settings.SKILLS_DIR.

    Returns:
        Lista de dicionários com informações públicas de cada Skill.
    """
    base_dir = Path(skills_dir or settings.SKILLS_DIR).resolve()

    if not base_dir.is_dir():
        return []

    skills: list[dict[str, Any]] = []

    for entry in sorted(base_dir.iterdir()):
        if not entry.is_dir():
            continue
        skill_file = entry / "SKILL.md"
        if not skill_file.is_file():
            continue

        skill_name = entry.name
        try:
            detail = load_skill(skill_name, str(base_dir))
            skills.append(
                {
                    "name": detail.name,
                    "description": detail.description,
                    "version": detail.version,
                    "tools": [t.name for t in detail.tools],
                }
            )
        except (SkillLoadError, SkillValidationError):
            # Skills inválidas são ignoradas no discovery (não quebram a listagem)
            continue

    return skills
