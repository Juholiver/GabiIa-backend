# Gabizinha AI — Backend

Backend do assistente pessoal Gabizinha AI para Android (apenas backend nesta etapa).
O frontend React Native será desenvolvido posteriormente e consumirá esta API REST.

## Estrutura (Fase 2)

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py      # pydantic-settings (inclui AI_PROVIDER, NVIDIA_*, OLLAMA_*)
│   │   ├── logging.py     # logging configurado
│   │   └── security.py    # CORS restrito por ambiente
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py        # dependências injetáveis
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── health.py  # GET /api/v1/health
│   │       └── providers.py  # GET /api/v1/providers (diagnóstico)
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base.py        # contrato abstrato AIProvider + AIProviderError
│   │   ├── nvidia.py      # NVIDIAProvider (SDK OpenAI)
│   │   ├── ollama.py      # OllamaProvider (httpx)
│   │   └── registry.py    # factory get_provider()
│   └── schemas/
│       └── __init__.py
├── tests/
│   ├── __init__.py
│   ├── test_health.py
│   └── test_providers.py
├── .env.example
├── .gitignore
├── requirements.txt
├── pytest.ini
└── README.md
```

## Variáveis de ambiente (Fase 2)

Adicione ao `.env` (copie de `.env.example`):

```ini
# Provedores de IA
AI_PROVIDER=nvidia

# NVIDIA API (compatível com OpenAI)
NVIDIA_API_KEY=
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_MODEL=

# Ollama (local)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=
```

- `AI_PROVIDER`: `nvidia` ou `ollama`.
- `NVIDIA_*` e `OLLAMA_*`: nunca inclua chaves reais no repositório.

## Pré-requisitos

- Python 3.11+ (testado com Python 3.12.10)
- pip

## Setup local (Windows)

### Criar e ativar ambiente virtual

**PowerShell:**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**CMD:**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

### Instalar dependências

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

### Variáveis de ambiente

Copie o exemplo e ajuste se necessário:

```powershell
copy .env.example .env
```

O arquivo `.env` é ignorado pelo Git (`.gitignore`) e nunca deve conter chaves reais.

## Executar a API

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Ou, a partir da pasta `backend`:

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## URLs locais

- API: http://localhost:8000
- Health: http://localhost:8000/api/v1/health
- Provedor ativo: http://localhost:8000/api/v1/providers
- Swagger/OpenAPI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

O endpoint `GET /api/v1/providers` retorna apenas nome do provedor, modelo e status de configuração — nunca expõe chaves de API.

## Executar testes

```powershell
pytest -q
```

## Qualidade (lint e formatação)

```powershell
ruff check .
ruff format --check .
```

## Status das fases

- [x] Fase 0 — Inspeção e planejamento
- [x] Fase 1 — Fundação FastAPI (health, config, logging, CORS)
- [x] Fase 2 — Provedores de IA (NVIDIA e Ollama)
- [ ] Fase 3 — Chat e Agent Orchestrator (próximo passo recomendado)
- [ ] Fase 4 — Skills engine
- [ ] Fase 5 — Tool Registry e tool calling
- [ ] Fase 6 — Pesquisa web e notícias
- [ ] Fase 7 — PostgreSQL, histórico e memória
- [ ] Fase 8 — Tarefas e lembretes
- [ ] Fase 9 — Segurança, qualidade e observabilidade
- [ ] Fase 10 — Docker, CI/CD e deploy
- [ ] Fase 11 — API pronta para o React Native
