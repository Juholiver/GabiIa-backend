"""Testes do sistema de Skills (Fase 4).

Cobre: skill válida, inválida, duplicada, ferramenta não permitida,
path traversal, listagem e detalhes via API.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.skills.loader import SkillLoadError, list_skills, load_skill
from app.skills.validator import SkillValidationError, validate_frontmatter

# ---------------------------------------------------------------------------
# Validador
# ---------------------------------------------------------------------------


def test_validate_frontmatter_valid() -> None:
    raw = {
        "name": "news",
        "description": "Pesquisa e resume notícias atuais.",
        "version": "1.0.0",
        "tools": ["search_news"],
    }
    info = validate_frontmatter(raw)
    assert info.name == "news"
    assert info.description == "Pesquisa e resume notícias atuais."
    assert info.version == "1.0.0"
    assert [t.name for t in info.tools] == ["search_news"]


def test_validate_frontmatter_missing_name() -> None:
    raw = {"description": "x", "version": "1.0.0", "tools": []}
    with pytest.raises(SkillValidationError) as exc:
        validate_frontmatter(raw)
    assert exc.value.skill_name is None


def test_validate_frontmatter_empty_name() -> None:
    raw = {"name": "  ", "description": "x", "version": "1.0.0", "tools": []}
    with pytest.raises(SkillValidationError):
        validate_frontmatter(raw)


def test_validate_frontmatter_invalid_name_chars() -> None:
    raw = {"name": "News Skill!", "description": "x", "version": "1.0.0", "tools": []}
    with pytest.raises(SkillValidationError):
        validate_frontmatter(raw)


def test_validate_frontmatter_path_traversal_name() -> None:
    raw = {
        "name": "../../etc/passwd",
        "description": "x",
        "version": "1.0.0",
        "tools": [],
    }
    with pytest.raises(SkillValidationError):
        validate_frontmatter(raw)


def test_validate_frontmatter_missing_description() -> None:
    raw = {"name": "news", "version": "1.0.0", "tools": []}
    with pytest.raises(SkillValidationError):
        validate_frontmatter(raw)


def test_validate_frontmatter_empty_description() -> None:
    raw = {"name": "news", "description": "   ", "version": "1.0.0", "tools": []}
    with pytest.raises(SkillValidationError):
        validate_frontmatter(raw)


def test_validate_frontmatter_invalid_version() -> None:
    raw = {"name": "news", "description": "x", "version": "latest", "tools": []}
    with pytest.raises(SkillValidationError):
        validate_frontmatter(raw)


def test_validate_frontmatter_empty_version() -> None:
    raw = {"name": "news", "description": "x", "version": "", "tools": []}
    with pytest.raises(SkillValidationError):
        validate_frontmatter(raw)


def test_validate_frontmatter_tool_not_allowed() -> None:
    raw = {
        "name": "bad",
        "description": "x",
        "version": "1.0.0",
        "tools": ["execute_arbitrary_code"],
    }
    with pytest.raises(SkillValidationError) as exc:
        validate_frontmatter(raw)
    assert "não está na allowlist" in str(exc.value)


def test_validate_frontmatter_duplicate_tool() -> None:
    raw = {
        "name": "bad",
        "description": "x",
        "version": "1.0.0",
        "tools": ["search_news", "search_news"],
    }
    with pytest.raises(SkillValidationError) as exc:
        validate_frontmatter(raw)
    assert "duplicada" in str(exc.value)


def test_validate_frontmatter_tool_not_string() -> None:
    raw = {
        "name": "bad",
        "description": "x",
        "version": "1.0.0",
        "tools": [123],
    }
    with pytest.raises(SkillValidationError):
        validate_frontmatter(raw)


def test_validate_frontmatter_not_dict() -> None:
    with pytest.raises(SkillValidationError):
        validate_frontmatter("não é um dict")  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------


def test_load_skill_news_valid() -> None:
    detail = load_skill("news")
    assert detail.name == "news"
    assert detail.description == "Pesquisa e resume notícias atuais."
    assert detail.version == "1.0.0"
    assert "search_news" in [t.name for t in detail.tools]
    assert detail.instructions
    assert "Instruções da Skill" in detail.instructions


def test_load_skill_research_valid() -> None:
    detail = load_skill("research")
    assert detail.name == "research"
    assert detail.description == "Pesquisa e sintetiza informações sobre um tópico."
    assert detail.version == "1.0.0"
    assert "search_web" in [t.name for t in detail.tools]
    assert detail.instructions


def test_load_skill_not_found() -> None:
    with pytest.raises(SkillLoadError) as exc:
        load_skill("skill_inexistente")
    assert exc.value.skill_name == "skill_inexistente"


def test_load_skill_path_traversal() -> None:
    with pytest.raises(SkillLoadError):
        load_skill("../../etc/passwd")


def test_list_skills_returns_news_and_research() -> None:
    skills = list_skills()
    names = [s["name"] for s in skills]
    assert "news" in names
    assert "research" in names


def test_list_skills_no_instructions() -> None:
    """Discovery não expõe instruções completas (conteúdo não confiável)."""
    skills = list_skills()
    for s in skills:
        assert "instructions" not in s
        assert "name" in s
        assert "description" in s
        assert "version" in s
        assert "tools" in s


def test_list_skills_empty_dir(tmp_path: Path) -> None:
    skills = list_skills(str(tmp_path))
    assert skills == []


# ---------------------------------------------------------------------------
# API de Skills
# ---------------------------------------------------------------------------


def test_api_list_skills() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/skills")
    assert response.status_code == 200
    data = response.json()
    names = [s["name"] for s in data]
    assert "news" in names
    assert "research" in names
    # Sem instruções na listagem
    for s in data:
        assert "instructions" not in s


def test_api_get_skill_news() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/skills/news")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "news"
    assert data["description"] == "Pesquisa e resume notícias atuais."
    assert data["version"] == "1.0.0"
    tool_names = [t["name"] for t in data["tools"]]
    assert "search_news" in tool_names
    assert "instructions" in data
    assert data["instructions"]


def test_api_get_skill_research() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/skills/research")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "research"
    assert data["description"] == "Pesquisa e sintetiza informações sobre um tópico."
    assert data["version"] == "1.0.0"
    tool_names = [t["name"] for t in data["tools"]]
    assert "search_web" in tool_names
    assert "instructions" in data


def test_api_get_skill_not_found_404() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/skills/skill_inexistente")
    assert response.status_code == 404


def test_api_get_skill_path_traversal_404() -> None:
    client = TestClient(app)
    response = client.get("/api/v1/skills/../../etc/passwd")
    assert response.status_code == 404
