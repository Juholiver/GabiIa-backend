"""Registry de Skills (Fase 4).

Mantém o registro de Skills disponíveis e expõe operações de discovery
(eleito apenas nome e descrição inicialmente) e carregamento sob demanda
do conteúdo completo.
"""

from __future__ import annotations

from app.core.config import settings
from app.schemas.skill import SkillDetail
from app.skills.loader import SkillLoadError, list_skills, load_skill


class SkillRegistry:
    """Registry de Skills disponíveis."""

    def __init__(self, skills_dir: str | None = None) -> None:
        self._skills_dir = skills_dir or settings.SKILLS_DIR

    def list_available(self) -> list[dict]:
        """Retorna informações públicas de todas as Skills válidas.

        Apenas nome, descrição, versão e ferramentas — sem instruções
        completas (conteúdo não confiável).
        """
        return list_skills(self._skills_dir)

    def get_detail(self, name: str) -> SkillDetail:
        """Carrega os detalhes completos de uma Skill (instruções incluídas).

        Raises:
            KeyError: se a Skill não existir.
            ValueError: se a Skill for inválida.
        """
        try:
            return load_skill(name, self._skills_dir)
        except SkillLoadError as exc:
            if "não encontrada" in str(exc) or "não existe" in str(exc):
                raise KeyError(f"Skill não encontrada: {name}") from exc
            raise ValueError(f"Skill inválida: {name}") from exc

    def has_skill(self, name: str) -> bool:
        """Verifica se uma Skill existe e é válida."""
        try:
            self.get_detail(name)
            return True
        except (KeyError, ValueError):
            return False

    def skill_names(self) -> list[str]:
        """Retorna os nomes de todas as Skills válidas."""
        return [s["name"] for s in self.list_available()]
