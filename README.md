# Gabizinha AI — Backend

Backend do assistente pessoal **Gabizinha AI** (versão Android será
desenvolvida posteriormente em React Native e consumirá esta API REST).

Conversação em português brasileiro, provedores NVIDIA (cloud) e Ollama
(local), Skills inspiradas no `SKILL.md` do Claude Code, ferramentas
registradas (busca web, notícias, clima, lembretes), histórico e memória
persistentes, autenticação JWT e documentação OpenAPI.

## Estrutura do repositório

```text
Gabi/
├── backend/            # API FastAPI (Python 3.12)
│   ├── app/            # Código da aplicação
│   ├── alembic/        # Migrations do banco
│   ├── tests/          # Suíte pytest (123 testes)
│   ├── Dockerfile      # Imagem de produção (non-root)
│   └── README.md       # Documentação detalhada do backend
├── infra/
│   └── docker-compose.yml  # API + PostgreSQL local
├── docs/
│   └── deploy.md       # Guia de deploy, rollback, logs e backup
├── .github/workflows/
│   └── backend-ci.yml  # CI: lint, testes e build Docker
└── PROMPT.md           # Plano de desenvolvimento por fases
```

## Início rápido (Windows)

```powershell
# 1. Subir banco + API com Docker
docker compose -f infra/docker-compose.yml up --build

# 2. Verificar
Invoke-RestMethod http://localhost:8000/api/v1/health
```

Sem Docker para a API? Veja o setup manual em [`backend/README.md`](backend/README.md).

- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/api/v1/health

## Qualidade

```powershell
cd backend
ruff check .
ruff format --check .
pytest -q
```

O CI (GitHub Actions) executa esses mesmos passos em todo push/PR para `master`.

## Documentação

- Backend, endpoints e variáveis: [`backend/README.md`](backend/README.md)
- **API para o React Native (contrato completo)**: [`docs/api.md`](docs/api.md)
- Especificação OpenAPI (gerada): [`docs/openapi.json`](docs/openapi.json)
- Deploy (Render/VPS, HTTPS, rollback, backup): [`docs/deploy.md`](docs/deploy.md)
- Plano de fases: [`PROMPT.md`](PROMPT.md)

## Status das fases

- [x] Fases 0–9 — fundação, provedores, chat, skills, tools, busca, banco,
      tarefas e segurança
- [x] Fase 10 — Docker, CI/CD e deploy
- [x] Fase 11 — API pronta para o React Native

## Segurança

- Nunca commite chaves reais (`.env` está no `.gitignore`).
- Segredos vivem em variáveis de ambiente / secrets do provedor de deploy.
- O app mobile não recebe chaves de provedores de IA — apenas consome esta API.
