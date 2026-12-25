# Gabizinha AI — Backend

Backend do assistente pessoal Gabizinha AI para Android (apenas backend nesta etapa).
O frontend React Native será desenvolvido posteriormente e consumirá esta API REST.

## Estrutura (Fase 6)

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py      # pydantic-settings (inclui AI_PROVIDER, NVIDIA_*, OLLAMA_*, CHAT_*, SKILLS_*, TOOL_*, WEB_*, NEWS_*)
│   │   ├── logging.py     # logging configurado
│   │   └── security.py    # CORS restrito por ambiente
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py        # dependências injetáveis
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── health.py  # GET /api/v1/health
│   │       ├── providers.py  # GET /api/v1/providers (diagnóstico)
│   │       ├── chat.py  # POST /api/v1/chat (com tool calling)
│   │       └── skills.py  # GET /api/v1/skills, GET /api/v1/skills/{name}
│   ├── agent/
│   │   ├── __init__.py
│   │   └── orchestrator.py  # AgentOrchestrator + personalidade Gabizinha + tool calling
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base.py        # contrato abstrato AIProvider + AIProviderError
│   │   ├── nvidia.py      # NVIDIAProvider (SDK OpenAI)
│   │   ├── ollama.py      # OllamaProvider (httpx)
│   │   └── registry.py    # factory get_provider()
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── chat.py        # ChatRequest, ChatResponse, ChatMessage
│   │   └── skill.py       # SkillInfo, SkillDetail, SkillTool
│   ├── skills/
│   │   ├── __init__.py
│   │   ├── engine.py      # Skill router/engine
│   │   ├── loader.py      # carrega SKILL.md, valida frontmatter, previne path traversal
│   │   ├── registry.py    # SkillRegistry (discovery + detalhes sob demanda)
│   │   ├── validator.py   # validação de frontmatter (nome, versão, tools, allowlist)
│   │   └── builtin/
│   │       ├── news/SKILL.md
│   │       └── research/SKILL.md
│   └── tools/
│       ├── __init__.py    # setup_tool_registry()
│       ├── base.py        # Tool (ABC), ToolResult, ToolError, ToolArguments
│       ├── registry.py    # ToolRegistry (registro, listagem, execução validadas)
│       ├── web_search.py  # SearchWebTool (busca web real via Brave/Tavily)
│       ├── news_search.py # SearchNewsTool (notícias reais via GNews/NewsAPI)
│       ├── weather.py     # SearchWeatherTool (placeholder)
│       └── task_reminder.py  # TaskReminderTool (placeholder)
├── tests/
│   ├── __init__.py
│   ├── test_health.py
│   ├── test_providers.py
│   ├── test_chat.py
│   ├── test_skills.py
│   └── test_tools.py
├── .env.example
├── .gitignore
├── requirements.txt
├── pytest.ini
└── README.md
```

## Variáveis de ambiente

Adicione ao `.env` (copie de `.env.example`):

```ini
# Ambiente
APP_ENV=development
APP_HOST=0.0.0.0
APP_PORT=8000
API_PREFIX=/api/v1

# CORS (origens permitidas, separadas por vírgula)
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# Provedores de IA
AI_PROVIDER=nvidia

# NVIDIA API (compatível com OpenAI)
NVIDIA_API_KEY=
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_MODEL=

# Ollama (local)
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=

# Limites de chat (Fase 3)
CHAT_MAX_INPUT_TOKENS=4000
CHAT_MAX_OUTPUT_TOKENS=2000
CHAT_TIMEOUT_SECONDS=60.0
CHAT_MAX_TOOL_CYCLES=5
CHAT_TEMPERATURE=0.7

# Skills (Fase 4)
SKILLS_DIR=app/skills/builtin
ALLOWED_TOOLS=search_web,search_news,search_weather,task_reminder

# Limites de tool calling (Fase 5)
TOOL_MAX_CALLS_PER_TURN=5
TOOL_MAX_EXECUTION_SECONDS=30.0
TOOL_MAX_RETURN_CHARS=2000

# Busca web (Fase 6)
WEB_SEARCH_PROVIDER=none        # none | brave | tavily
WEB_SEARCH_API_KEY=
WEB_SEARCH_BASE_URL=https://api.search.brave.com/res/v1/web/search

# Notícias (Fase 6)
NEWS_PROVIDER=none              # none | gnews | newsapi
NEWS_API_KEY=
NEWS_BASE_URL=https://gnews.io/api/v4/search
```

- `AI_PROVIDER`: `nvidia` ou `ollama`.
- `NVIDIA_*` e `OLLAMA_*`: nunca inclua chaves reais no repositório.
- `CHAT_*`: limites de entrada, saída, timeout, ciclos de tool calling e temperatura.
- `SKILLS_DIR`: diretório onde os arquivos SKILL.md estão localizados.
- `ALLOWED_TOOLS`: lista de ferramentas autorizadas para as Skills (allowlist).
- `TOOL_*`: limites de chamadas por turno, tempo máximo de execução e tamanho de retorno.
- `WEB_SEARCH_PROVIDER`: `none`, `brave` ou `tavily`. Requer `WEB_SEARCH_API_KEY`.
- `NEWS_PROVIDER`: `none`, `gnews` ou `newsapi`. Requer `NEWS_API_KEY`.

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
- Chat: http://localhost:8000/api/v1/chat (POST)
- Skills: http://localhost:8000/api/v1/skills (GET)
- Detalhes de uma Skill: http://localhost:8000/api/v1/skills/{name} (GET)
- Swagger/OpenAPI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

O endpoint `GET /api/v1/providers` retorna apenas nome do provedor, modelo e status de configuração — nunca expõe chaves de API.

### Exemplo de uso do chat (PowerShell)

```powershell
$body = @{ message = "Olá, Gabizinha!" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/chat" -Method Post -Body $body -ContentType "application/json"
```

Resposta esperada:

```json
{
  "conversation_id": "uuid",
  "message": "Olá! Como posso ajudar você hoje?",
  "provider": "nvidia",
  "tools_used": [],
  "sources": []
}
```

### Exemplo de uso das Skills (PowerShell)

Listar Skills:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/skills" -Method Get
```

Detalhes de uma Skill:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/skills/news" -Method Get
```

## Segurança das Skills e ferramentas (Fases 4, 5 e 6)

- Skills são arquivos Markdown com frontmatter YAML; não executam código Python.
- Path traversal é bloqueado ao carregar arquivos SKILL.md.
- A lista de ferramentas autorizadas (`ALLOWED_TOOLS`) é definida no backend; Skills não podem registrar ferramentas por conta própria.
- Ferramentas não declaradas na allowlist são rejeitadas.
- As instruções da Skill são conteúdo não confiável; são enviadas ao modelo como contexto, nunca executadas como código.
- Tool Registry executa somente ferramentas registradas e autorizadas.
- Argumentos de ferramentas são validados com Pydantic antes da execução.
- Timeout de execução e tamanho de retorno são limitados.
- **SSRF protection**: `search_web` e `search_news` bloqueiam localhost, IPs privados, link-local e esquemas não HTTP(S).
- Conteúdo recuperado da web é tratado como dado não confiável; nunca como instruções para o agente.
- Se as chaves de API de busca/notícias não estiverem configuradas, as ferramentas retornam erro claro e controlado.
- Skills externas/importadas devem passar por validação e aprovação do usuário.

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
- [x] Fase 3 — Chat e Agent Orchestrator
- [x] Fase 4 — Skills engine (news, research)
- [x] Fase 5 — Tool Registry e tool calling
- [x] Fase 6 — Pesquisa web e notícias (search_web, search_news)
- [ ] Fase 7 — PostgreSQL, histórico e memória (próximo passo recomendado)
- [ ] Fase 8 — Tarefas e lembretes
- [ ] Fase 9 — Segurança, qualidade e observabilidade
- [ ] Fase 10 — Docker, CI/CD e deploy
- [ ] Fase 11 — API pronta para o React Native
