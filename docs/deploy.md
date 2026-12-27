# Deploy — Gabizinha AI Backend (Fase 10)

Guia de implantação em produção. **Nenhum deploy real foi executado** e nenhuma
conta externa foi alterada — esta etapa apenas prepara e documenta o processo.

## 1. Variáveis de ambiente de produção

Copie `backend/.env.example` e defina os valores. Em produção, os segredos
**nunca** são gravados no repositório nem na imagem Docker — use as variáveis de
ambiente do provedor de deploy.

| Variável | Obrigatória | Descrição |
|---|---|---|
| `APP_ENV` | Sim | `production` em produção (ativa CORS restrito e validações) |
| `API_PREFIX` | Não | Padrão `/api/v1` |
| `CORS_ORIGINS` | Sim | Origens do app/web separadas por vírgula. Nunca `*` em produção |
| `SECRET_KEY` | **Sim** | Gere com `python -c "import secrets; print(secrets.token_urlsafe(64))"`. Rotacione periodicamente |
| `DATABASE_URL` | **Sim** | `postgresql+asyncpg://user:senha@host:5432/gabizinha` |
| `AI_PROVIDER` | Sim | `nvidia` ou `ollama` |
| `NVIDIA_API_KEY` | Se `AI_PROVIDER=nvidia` | Chave da NVIDIA. Nunca no Git |
| `NVIDIA_MODEL` | Se `AI_PROVIDER=nvidia` | ID do modelo (ex.: `meta/llama-3.1-70b-instruct`) |
| `OLLAMA_BASE_URL` / `OLLAMA_MODEL` | Se `AI_PROVIDER=ollama` | Apenas se Ollama acessível pela rede do deploy |
| `WEB_SEARCH_PROVIDER` / `WEB_SEARCH_API_KEY` | Não | `none`, `brave` ou `tavily` |
| `NEWS_PROVIDER` / `NEWS_API_KEY` | Não | `none`, `gnews` ou `newsapi` |
| `RATE_LIMIT` | Não | Padrão `60/minute` |
| `DEFAULT_TIMEZONE` | Não | Padrão `America/Sao_Paulo` |

Regras:

1. Nunca commite `.env` com segredos reais (o `.gitignore` já bloqueia).
2. Nunca exponha `NVIDIA_API_KEY`/`NEWS_API_KEY` ao app React Native — o mobile
   fala apenas com este backend.
3. Rotacione `SECRET_KEY` com cuidado: invalida todos os tokens JWT emitidos.

## 2. Build e verificação local da imagem

```powershell
# Na raiz do repositório (PowerShell)
docker compose -f infra/docker-compose.yml up --build
docker compose -f infra/docker-compose.yml ps
Invoke-RestMethod http://localhost:8000/api/v1/health
```

```cmd
:: CMD
docker compose -f infra\docker-compose.yml up --build
curl http://localhost:8000/api/v1/health
```

Subir somente o banco (para rodar a API fora do Docker):

```powershell
docker compose -f infra/docker-compose.yml up -d db
```

O container executa `alembic upgrade head` automaticamente na subida, portanto
**as migrations rodam a cada deploy** de forma atômica antes do Uvicorn subir.

## 3. CI (GitHub Actions)

Workflow: `.github/workflows/backend-ci.yml`

- **lint-and-test**: `ruff check`, `ruff format --check`, `pytest -q` com
  PostgreSQL 16 como serviço.
- **build-docker**: build da imagem do backend (roda somente se lint+testes
  passarem). Push opcional para o Docker Hub se os secrets `DOCKERHUB_USERNAME`
  e `DOCKERHUB_TOKEN` estiverem configurados no repositório.

Secrets opcionais do repositório GitHub:

- `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN` — habilitam o push da imagem.

## 4. Opção A — Render (PaaS)

1. Crie um **Web Service** apontando para o repositório.
2. **Runtime**: Docker (usa o `backend/Dockerfile`).
3. **Start command**: `sh -c "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT"`.
   (O Render injeta `$PORT`; adicione `APP_PORT=$PORT` nas variáveis se preferir.)
4. Crie um **PostgreSQL** gerenciado no Render e copie o `DATABASE_URL`
   (formato `postgresql+asyncpg://...`) para as variáveis do Web Service.
5. Defina `APP_ENV=production` e as variáveis da tabela da seção 1 nos
   **Environment** do Render (painel → Secrets).
6. HTTPS: o Render fornece certificado TLS automaticamente no domínio
   `*.onrender.com`; use domínio próprio apontando para o serviço.
7. Health check path: `/api/v1/health`.

## 5. Opção B — VPS com Docker

1. Servidor Linux com Docker e Docker Compose instalados.
2. Clone o repositório no servidor (ou use a imagem publicada no Docker Hub).
3. Crie `/opt/gabizinha/.env` com as variáveis de produção (`chmod 600 .env`).
4. Suba os serviços:

   ```bash
   docker compose -f infra/docker-compose.yml up -d --build
   docker compose -f infra/docker-compose.yml ps
   ```

5. **HTTPS**: exponha a API atrás de um proxy reverso com TLS — por exemplo
   Caddy (auto Let's Encrypt) ou Nginx + certbot. Não exponha a porta 8000
   diretamente na internet sem TLS.
6. Firewall: abra apenas 22 (SSH), 80 e 443.

Exemplo mínimo de `Caddyfile`:

```
api.seudominio.com {
    reverse_proxy localhost:8000
}
```

## 6. Rollback

1. Identifique o último commit saudável: `git log --oneline`.
2. Reverta e redesploye:

   ```bash
   git checkout <tag-versão-anterior>
   docker compose -f infra/docker-compose.yml up -d --build
   ```

3. **Migrations**: se a versão anterior contém migrations "para baixo", rode
   `alembic downgrade -1` no container antes do redeploy. Se as migrations são
   apenas aditivas (como as atuais 0001–0003), não é necessário — o schema
   anterior continua compatível.
4. Verifique o health check após o rollback:
   `GET /api/v1/health` e `GET /api/v1/health/detailed`.

## 7. Logs

- **Docker local/VPS**: `docker compose -f infra/docker-compose.yml logs -f backend`
- **Render**: painel → Web Service → Logs.
- A aplicação usa `structlog` em JSON com redaction automática de segredos
  (chaves de API, senhas e tokens nunca aparecem nos logs).
- Sem acesso a stack traces no cliente: erros HTTP retornam apenas
  `detail` seguro; o detalhe fica no log.

## 8. Backup do banco

**PostgreSQL gerenciado (Render, RDS, etc.):** ative backups automáticos
retidos por pelo menos 7 dias e teste o restore periodicamente.

**PostgreSQL em VPS (compose):**

```bash
# Backup
docker compose -f infra/docker-compose.yml exec db \
  pg_dump -U gabizinha -Fc gabizinha > backup_$(date +%F).dump

# Restore
docker compose -f infra/docker-compose.yml exec -T db \
  pg_restore -U gabizinha -d gabizinha --clean --if-exists < backup_2026-01-01.dump
```

Agende com `cron` (ex.: diário às 3h) e guarde o backup fora do servidor
(ex.: bucket de storage com retenção configurada).

## 9. Checklist de produção

- [ ] `APP_ENV=production`
- [ ] `SECRET_KEY` forte e fora do Git
- [ ] `DATABASE_URL` apontando para o banco gerenciado
- [ ] `CORS_ORIGINS` restrito às origens reais do app
- [ ] Chaves de IA/Busca nos secrets do provedor, não no repositório
- [ ] HTTPS ativo no proxy/PaaS
- [ ] Health check configurado (`/api/v1/health`)
- [ ] Backup automático do banco ativo e restore testado
- [ ] CI verde no commit que será deployado
