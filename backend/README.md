# Gabizinha AI — Backend

Backend do assistente pessoal Gabizinha AI para Android (apenas backend nesta etapa).
O frontend React Native será desenvolvido posteriormente e consumirá esta API REST.

## Estrutura (Fase 10)

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py      # pydantic-settings (inclui AI_PROVIDER, NVIDIA_*, OLLAMA_*, CHAT_*, SKILLS_*, TOOL_*, WEB_*, NEWS_*, DATABASE_URL, DEFAULT_TIMEZONE, SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, RATE_LIMIT)
│   │   ├── logging.py     # logging estruturado com structlog + redaction de segredos
│   │   ├── security.py    # CORS por ambiente, hash de senha (bcrypt), JWT, redaction
│   │   └── rate_limit.py  # rate limiting com slowapi
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py        # dependências injetáveis (get_db, get_app_name)
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── health.py  # GET /api/v1/health, GET /api/v1/health/detailed
│   │       ├── providers.py  # GET /api/v1/providers (diagnóstico)
│   │       ├── chat.py  # POST /api/v1/chat (com tool calling + persistência)
│   │       ├── skills.py  # GET /api/v1/skills, GET /api/v1/skills/{name}
│   │       ├── conversations.py  # GET/DELETE /api/v1/conversations/{id}
│   │       ├── memory.py  # GET/POST/DELETE /api/v1/memory
│   │       └── tasks.py  # CRUD /api/v1/tasks, due-reminders, notification-sent
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── router.py    # POST /api/v1/auth/register, /api/v1/auth/login, /api/v1/auth/logout, /api/v1/auth/me
│   │   ├── dependencies.py  # get_current_user (validação de JWT)
│   │   └── models.py    # UserRegister, UserLogin, TokenResponse, UserInfo
│   ├── agent/
│   │   ├── __init__.py
│   │   └── orchestrator.py  # AgentOrchestrator + personalidade Gabizinha + tool calling + persistência
│   ├── database/
│   │   ├── __init__.py
│   │   ├── models.py      # Modelos SQLAlchemy (User, Conversation, Message, Memory, Task)
│   │   ├── session.py     # Engine async, session factory, get_db dependency
│   │   └── repositories/
│   │       ├── __init__.py
│   │       ├── conversation.py
│   │       ├── memory.py
│   │       └── task.py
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
│   ├── services/
│   │   ├── __init__.py
│   │   ├── conversation.py
│   │   ├── memory.py
│   │   └── task.py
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
│   ├── test_tools.py
│   ├── test_database.py   # repositórios, serviços, isolamento (SQLite em memória)
│   └── test_tasks.py      # tarefas/lembretes, validações, recorrência (SQLite em memória)
├── alembic/
│   ├── env.py             # configuração do Alembic (async)
│   └── versions/
│       ├── 0001_initial_schema.py
│       ├── 0002_add_notification_sent.py
│       └── 0003_add_hashed_password.py
├── alembic.ini            # configuração do Alembic
├── .env.example
├── .gitignore
├── .dockerignore
├── Dockerfile
├── requirements.txt
├── pytest.ini
├── pyproject.toml         # configuração do Ruff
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

# Banco de dados (Fase 7)
DATABASE_URL=postgresql+asyncpg://gabizinha:gabizinha@localhost:5432/gabizinha

# Tarefas e lembretes (Fase 8)
DEFAULT_TIMEZONE=America/Sao_Paulo

# Segurança (Fase 9)
SECRET_KEY=sua_chave_secreta_aqui_mude_em_producao
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
RATE_LIMIT=60/minute
```

- `SECRET_KEY`: chave secreta para assinatura de JWT. **Mude em produção!** Nunca inclua no repositório.
- `ALGORITHM`: algoritmo de assinatura JWT (padrão: HS256).
- `ACCESS_TOKEN_EXPIRE_MINUTES`: tempo de expiração do token em minutos (padrão: 60).
- `RATE_LIMIT`: limite de requisições por minuto (padrão: 60/minute).
- Todas as outras variáveis seguem as fases anteriores.

## Pré-requisitos

- Python 3.11+ (testado com Python 3.12.10)
- pip
- Docker e Docker Compose (para PostgreSQL)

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

**IMPORTANTE:** Altere `SECRET_KEY` no `.env` antes de usar em produção. Nunca inclua chaves reais no repositório.

### Iniciar PostgreSQL via Docker Compose

```powershell
docker compose up -d db
```

### Executar a API

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Ou, a partir da pasta `backend`:

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Ou subir tudo com Docker Compose:

```powershell
docker compose up --build
```

## URLs locais

- API: http://localhost:8000
- Health: http://localhost:8000/api/v1/health
- Health detalhado: http://localhost:8000/api/v1/health/detailed
- Provedor ativo: http://localhost:8000/api/v1/providers
- Chat: http://localhost:8000/api/v1/chat (POST, autenticado)
- Skills: http://localhost:8000/api/v1/skills (GET)
- Detalhes de uma Skill: http://localhost:8000/api/v1/skills/{name} (GET)
- Conversas: http://localhost:8000/api/v1/conversations (GET, autenticado)
- Mensagens de uma conversa: http://localhost:8000/api/v1/conversations/{id} (GET, autenticado)
- Deletar conversa: http://localhost:8000/api/v1/conversations/{id} (DELETE, autenticado)
- Memórias: http://localhost:8000/api/v1/memory (GET, POST, autenticado)
- Detalhes de uma memória: http://localhost:8000/api/v1/memory/{id} (GET, DELETE, autenticado)
- Tarefas: http://localhost:8000/api/v1/tasks (GET, POST, autenticado)
- Detalhes de uma tarefa: http://localhost:8000/api/v1/tasks/{id} (GET, PUT, DELETE, autenticado)
- Lembretes vencidos: http://localhost:8000/api/v1/tasks/due-reminders (GET, autenticado)
- Marcar notificação enviada: http://localhost:8000/api/v1/tasks/{id}/notification-sent (POST, autenticado)
- Registrar usuário: http://localhost:8000/api/v1/auth/register (POST)
- Login: http://localhost:8000/api/v1/auth/login (POST)
- Logout: http://localhost:8000/api/v1/auth/logout (POST)
- Usuário autenticado: http://localhost:8000/api/v1/auth/me (GET, autenticado)
- Swagger/OpenAPI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

O endpoint `GET /api/v1/providers` retorna apenas nome do provedor, modelo e status de configuração — nunca expõe chaves de API.

### Exemplo de uso do chat (PowerShell)

```powershell
# 1. Registrar usuário
$regBody = @{ username = "meuusuario"; email = "usuario@email.com"; password = "MinhaSenha123" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/auth/register" -Method Post -Body $regBody -ContentType "application/json"

# 2. Fazer login e obter token
$loginBody = @{ username = "meuusuario"; password = "MinhaSenha123" } | ConvertTo-Json
$loginResp = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/auth/login" -Method Post -Body $loginBody -ContentType "application/json"
$token = $loginResp.access_token

# 3. Usar o chat com autenticação
$chatBody = @{ message = "Olá, Gabizinha!" } | ConvertTo-Json
$headers = @{ Authorization = "Bearer $token"; "Content-Type" = "application/json" }
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/chat" -Method Post -Body $chatBody -Headers $headers
```

Resposta esperada do chat:

```json
{
  "conversation_id": "uuid",
  "message": "Olá! Como posso ajudar você hoje?",
  "provider": "nvidia",
  "tools_used": [],
  "sources": []
}
```

O header `X-User-ID` foi substituído por autenticação JWT. O ID do usuário é extraído do token `sub`.

### Exemplo de uso das Skills (PowerShell)

Listar Skills:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/skills" -Method Get
```

Detalhes de uma Skill:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/skills/news" -Method Get
```

### Exemplo de uso de memórias (PowerShell)

Listar memórias:

```powershell
$headers = @{ Authorization = "Bearer $token" }
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/memory" -Method Get -Headers $headers
```

Criar/atualizar memória:

```powershell
$body = @{ key = "comida_favorita"; value = "pizza" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/memory" -Method Post -Body $body -ContentType "application/json" -Headers $headers
```

### Exemplo de uso de tarefas/lembretes (PowerShell)

Listar tarefas:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/tasks" -Method Get -Headers $headers
```

Criar tarefa:

```powershell
$body = @{ title = "Estudar Python"; description = "Estudar FastAPI e SQLAlchemy" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/tasks" -Method Post -Body $body -ContentType "application/json" -Headers $headers
```

Obter lembretes vencidos:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/tasks/due-reminders" -Method Get -Headers $headers
```

## Segurança (Fase 9)

- **Autenticação JWT**: estateless, adequado para apps mobile (React Native). Token expira após `ACCESS_TOKEN_EXPIRE_MINUTES`.
- **Hash de senha**: bcrypt via `passlib`. Senhas nunca são armazenadas em texto plano.
- **Rate limiting**: `slowapi` limita requisições por IP (padrão: 60/minuto via `RATE_LIMIT`).
- **CORS por ambiente**: em produção, origens curinga não são permitidas.
- **Logs estruturados**: `structlog` em formato JSON com redaction automática de segredos (chaves de API, senhas, tokens).
- **Health check detalhado**: `GET /api/v1/health/detailed` verifica PostgreSQL e provedores de IA sem expor detalhes confidenciais.
- **Redaction de segredos**: chaves de API e tokens são mascarados nos logs.
- **Skills**: não executam código Python; allowlist de ferramentas; conteúdo não confiável tratado como dados.
- **SSRF protection**: `search_web` e `search_news` bloqueiam localhost, IPs privados, link-local.

## Banco de dados (Fase 7)

- SQLAlchemy 2.x com asyncpg para conexão assíncrona.
- Alembic para migrations (`alembic upgrade head`).
- Tabelas: users, conversations, messages, memories, tasks.
- Isolamento por usuário via autenticação JWT (sub do token).
- Memórias são explícitas e editáveis — não salvam automaticamente informações sensíveis.

## Tarefas e lembretes (Fase 8)

- Timezone por usuário (padrão configurável via `DEFAULT_TIMEZONE`, não assume universalmente).
- Validação de datas no passado: não permite criar/atualizar tarefas com `due_date` no passado.
- Recorrência: suporte a tarefas recorrentes (`is_recurring`).
- Campo `notification_sent`: marca se notificação já foi processada (preparação para disparo de notificações Android em fase futura).
- Endpoint `GET /api/v1/tasks/due-reminders`: retorna lembretes vencidos para notificação.
- Endpoint `POST /api/v1/tasks/{id}/notification-sent`: marca uma tarefa como notificação já enviada.
- O backend apenas gerencia lembretes; não afirma que notificações Android foram enviadas.

## Docker e CI/CD (Fase 10)

- **Dockerfile** (`backend/Dockerfile`): base `python:3.12-slim` fixada,
  execução como usuário não-root (`gabizinha`), migrations via
  `alembic upgrade head` antes do Uvicorn.
- **Docker Compose** (`infra/docker-compose.yml`): API + PostgreSQL 16 com
  healthchecks, `restart: unless-stopped` e volume persistente para o banco.
- **`.dockerignore`**: mantém as migrations na imagem (obrigatório para o
  `alembic upgrade head`) e exclui caches, `.env` e docs.
- **CI** (`.github/workflows/backend-ci.yml`): em todo push/PR para `master`
  roda `ruff check`, `ruff format --check`, `pytest -q` (com PostgreSQL como
  serviço) e só então builda a imagem Docker.
- **Deploy**: guia completo em [`docs/deploy.md`](../docs/deploy.md)
  (variáveis de produção, Render e VPS, HTTPS, secrets, rollback, logs e
  backup). Nenhum deploy real foi executado.

### Comandos Docker

```powershell
# Subir tudo (raiz do repositório)
docker compose -f infra/docker-compose.yml up --build

# Apenas o banco
docker compose -f infra/docker-compose.yml up -d db

# Logs
docker compose -f infra/docker-compose.yml logs -f backend

# Parar
docker compose -f infra/docker-compose.yml down
```

## Contrato da API para o React Native (Fase 11)

O contrato completo que o frontend consumirá está em
[`docs/api.md`](../docs/api.md), com todos os endpoints, autenticação, schemas,
erros, limites e exemplos. A especificação OpenAPI gerada do código está em
[`docs/openapi.json`](../docs/openapi.json) e o Swagger interativo em `/docs`.

Pontos de atenção para o client:

- `POST /api/v1/chat`, `POST /api/v1/auth/*` usam **JSON body**.
- `POST /api/v1/memory` e `POST/PUT /api/v1/tasks` usam **query parameters**.
- Erros seguem `{"detail": "..."}`; `401` = relogar, `429` = backoff.
- Nenhuma chave de provedor de IA é exposta ao mobile.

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
- [x] Fase 7 — PostgreSQL, histórico e memória
- [x] Fase 8 — Tarefas e lembretes (validação, recorrência, timezone)
- [x] Fase 9 — Segurança, qualidade e observabilidade (JWT, rate limiting, logs estruturados, health detalhado)
- [x] Fase 10 — Docker, CI/CD e deploy (Dockerfile non-root, Compose, GitHub Actions, guia de deploy)
- [x] Fase 11 — API pronta para o React Native (contrato em `docs/api.md` + `docs/openapi.json`)
