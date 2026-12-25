# Gabizinha AI — Backend

Backend do assistente pessoal Gabizinha AI para Android (apenas backend nesta etapa).
O frontend React Native será desenvolvido posteriormente e consumirá esta API REST.

## Estrutura (Fase 8)

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py      # pydantic-settings (inclui AI_PROVIDER, NVIDIA_*, OLLAMA_*, CHAT_*, SKILLS_*, TOOL_*, WEB_*, NEWS_*, DATABASE_URL, DEFAULT_TIMEZONE)
│   │   ├── logging.py     # logging configurado
│   │   └── security.py    # CORS restrito por ambiente
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py        # dependências injetáveis (get_db, get_app_name)
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── health.py  # GET /api/v1/health
│   │       ├── providers.py  # GET /api/v1/providers (diagnóstico)
│   │       ├── chat.py  # POST /api/v1/chat (com tool calling + persistência)
│   │       ├── skills.py  # GET /api/v1/skills, GET /api/v1/skills/{name}
│   │       ├── conversations.py  # GET/DELETE /api/v1/conversations/{id}
│   │       ├── memory.py  # GET/POST/DELETE /api/v1/memory
│   │       └── tasks.py  # CRUD /api/v1/tasks, due-reminders, notification-sent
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
│       └── 0002_add_notification_sent.py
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
```

- `AI_PROVIDER`: `nvidia` ou `ollama`.
- `NVIDIA_*` e `OLLAMA_*`: nunca inclua chaves reais no repositório.
- `CHAT_*`: limites de entrada, saída, timeout, ciclos de tool calling e temperatura.
- `SKILLS_DIR`: diretório onde os arquivos SKILL.md estão localizados.
- `ALLOWED_TOOLS`: lista de ferramentas autorizadas para as Skills (allowlist).
- `TOOL_*`: limites de chamadas por turno, tempo máximo de execução e tamanho de retorno.
- `WEB_SEARCH_PROVIDER`: `none`, `brave` ou `tavily`. Requer `WEB_SEARCH_API_KEY`.
- `NEWS_PROVIDER`: `none`, `gnews` ou `newsapi`. Requer `NEWS_API_KEY`.
- `DATABASE_URL`: URL de conexão com PostgreSQL (driver asyncpg).
- `DEFAULT_TIMEZONE`: fuso horário padrão para tarefas/lembretes do usuário.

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

O arquivo `.env` é ignorado pelo Git (`.gitignore`) e nunca deve conter chaves reais.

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
- Provedor ativo: http://localhost:8000/api/v1/providers
- Chat: http://localhost:8000/api/v1/chat (POST)
- Skills: http://localhost:8000/api/v1/skills (GET)
- Detalhes de uma Skill: http://localhost:8000/api/v1/skills/{name} (GET)
- Conversas: http://localhost:8000/api/v1/conversations (GET)
- Mensagens de uma conversa: http://localhost:8000/api/v1/conversations/{id} (GET)
- Deletar conversa: http://localhost:8000/api/v1/conversations/{id} (DELETE)
- Memórias: http://localhost:8000/api/v1/memory (GET, POST)
- Detalhes de uma memória: http://localhost:8000/api/v1/memory/{id} (GET, DELETE)
- Tarefas: http://localhost:8000/api/v1/tasks (GET, POST)
- Detalhes de uma tarefa: http://localhost:8000/api/v1/tasks/{id} (GET, PUT, DELETE)
- Lembretes vencidos: http://localhost:8000/api/v1/tasks/due-reminders (GET)
- Marcar notificação enviada: http://localhost:8000/api/v1/tasks/{id}/notification-sent (POST)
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

O header `X-User-ID` é usado para isolamento de dados por usuário. Em desenvolvimento, usa `dev-user` como padrão quando não informado.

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
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/memory" -Method Get
```

Criar/atualizar memória:

```powershell
$body = @{ key = "comida_favorita"; value = "pizza" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/memory" -Method Post -Body $body -ContentType "application/json"
```

### Exemplo de uso de tarefas/lembretes (PowerShell)

Listar tarefas:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/tasks" -Method Get
```

Criar tarefa:

```powershell
$body = @{ title = "Estudar Python"; description = "Estudar FastAPI e SQLAlchemy" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/tasks" -Method Post -Body $body -ContentType "application/json"
```

Obter lembretes vencidos:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/tasks/due-reminders" -Method Get
```

Marcar notificação como enviada:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/tasks/{id}/notification-sent" -Method Post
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

## Banco de dados (Fase 7)

- SQLAlchemy 2.x com asyncpg para conexão assíncrona.
- Alembic para migrations (`alembic upgrade head`).
- Tabelas: users, conversations, messages, memories, tasks.
- Isolamento por usuário via header `X-User-ID` (valor padrão `dev-user` em desenvolvimento).
- Memórias são explícitas e editáveis — não salvam automaticamente informações sensíveis.
- Notificações Android para tarefas serão preparadas na Fase 8.

## Tarefas e lembretes (Fase 8)

- Timezone por usuário (padrão configurável via `DEFAULT_TIMEZONE`, não assume universalmente).
- Validação de datas no passado: não permite criar/atualizar tarefas com `due_date` no passado.
- Recorrência: suporte a tarefas recorrentes (`is_recurring`).
- Campo `notification_sent`: marca se a notificação já foi processada (preparação para disparo de notificações Android em fase futura).
- Endpoint `GET /api/v1/tasks/due-reminders`: retorna lembretes vencidos para disparo de notificação.
- Endpoint `POST /api/v1/tasks/{id}/notification-sent`: marca uma tarefa como notificação já enviada.
- O backend apenas gerencia lembretes; não afirma que notificações Android foram enviadas.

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
- [ ] Fase 9 — Segurança, qualidade e observabilidade (próximo passo recomendado)
- [ ] Fase 10 — Docker, CI/CD e deploy
- [ ] Fase 11 — API pronta para o React Native
