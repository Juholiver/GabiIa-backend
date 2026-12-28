# API para o React Native (Fase 11)

Contrato completo da API REST que o app **Gabizinha AI Android** (React Native)
consumirá. Tudo que o mobile precisa está aqui: endpoints, autenticação,
schemas, erros e limites. **Nenhuma chave de provedor de IA é exposta ao app** —
o mobile fala apenas com este backend.

- Especificação OpenAPI (gerada do código): [`openapi.json`](openapi.json)
- Swagger interativo (API rodando): `http://localhost:8000/docs`

## 1. Base e convenções

| Item | Valor |
|---|---|
| Base URL (dev) | `http://localhost:8000` |
| Prefixo | `/api/v1` |
| Formato | JSON (`Content-Type: application/json`) |
| Encoding de datas | ISO 8601 com timezone (ex.: `2026-07-01T12:00:00+00:00`) ou `null` |
| IDs | UUID v4 (string) |
| Autenticação | `Authorization: Bearer <access_token>` |

### Formato de erro

Todos os erros seguem o padrão FastAPI:

```json
{ "detail": "mensagem segura para o cliente" }
```

`detail` pode ser string ou lista de erros de validação do Pydantic.
Stack traces, chaves de API e detalhes internos **nunca** aparecem.

### Códigos de status usados

| Código | Quando |
|---|---|
| `200` | Sucesso |
| `201` | Recurso criado |
| `204` | Removido (sem corpo) |
| `400` | Regra de negócio (ex.: data no passado, conversa inválida) |
| `401` | Sem token, token expirado ou credenciais inválidas |
| `404` | Recurso não encontrado (ou não pertence ao usuário) |
| `409` | Conflito (ex.: username já existe) |
| `422` | Payload/query inválido (validação) |
| `429` | Rate limit excedido (60/min por IP, padrão `RATE_LIMIT`) |
| `500` | Erro interno genérico |
| `502` | Provedor de IA retornou erro/inválido |
| `503` | Provedor de IA não configurado/indisponível |

## 2. Autenticação (JWT)

Fluxo: registrar → login → usar o token em todas as rotas protegidas →
descartar o token no logout (JWT é stateless; o servidor não armazena sessão).

### `POST /api/v1/auth/register` — público

```json
{ "username": "meuusuario", "email": "usuario@email.com", "password": "MinhaSenha123" }
```

- `username`: 3–50 chars · `password`: 8–128 chars · `email`: válido
- `201` → `UserInfo`; `409` se o username já existir

### `POST /api/v1/auth/login` — público

```json
{ "username": "meuusuario", "password": "MinhaSenha123" }
```

Resposta `200`:

```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

- `expires_in` em **segundos** (baseado em `ACCESS_TOKEN_EXPIRE_MINUTES`).
- `401` em credenciais inválidas.
- **No mobile:** guarde o token em secure storage (Keychain/Keystore) e
  relogue quando receber `401`.

### `GET /api/v1/auth/me` — autenticado

Retorna `UserInfo`:

```json
{ "id": "uuid", "username": "meuusuario", "email": "usuario@email.com" }
```

### `POST /api/v1/auth/logout` — público

Retorna `204`. Como JWT é stateless, o "logout" real é o app **descartar o
token**. Nada é invalidado no servidor.

## 3. Chat

### `POST /api/v1/chat` — autenticado

Request:

```json
{
  "message": "Olá, Gabizinha! O tempo está bom hoje?",
  "conversation_id": null,
  "provider": null
}
```

| Campo | Obrigatório | Descrição |
|---|---|---|
| `message` | Sim | 1–4000 caracteres |
| `conversation_id` | Não | `null` cria conversa nova; envie o ID retornado para continuar o histórico |
| `provider` | Não | `"nvidia"` ou `"ollama"`; `null` usa o configurado no servidor |

Resposta `200`:

```json
{
  "conversation_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "Olá! Está sim ☀️ Como posso ajudar você hoje?",
  "mood": "feliz",
  "provider": "nvidia",
  "tools_used": ["search_weather"],
  "sources": ["https://exemplo.com/fonte"]
}
```

- **Persistência:** envie sempre o `conversation_id` retornado nas mensagens
  seguintes para manter o contexto.
- `mood`: humor da resposta — `"feliz"`, `"normal"` ou `"brava"` (padrão
  `"normal"`). O frontend usa este campo para trocar o vídeo do avatar.
  O valor é produzido pelo modelo via marcador interno `MOOD: ...`, que é
  **removido** antes de a mensagem chegar ao cliente.
- `tools_used`: nomes das ferramentas executadas no turno.
- `sources`: URLs de fontes usadas (busca/notícias), quando houver.
- Erros: `400` (mensagem inválida), `502`/`503` (provedor), `429` (rate limit).

> Streaming (SSE) não está implementado — será avaliado em fase separada.
> Para o mobile, use a resposta única e mostre um indicador de "digitando…".

## 4. Conversas (histórico)

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/v1/conversations?limit=50` | Lista conversas do usuário |
| `GET` | `/api/v1/conversations/{id}` | Mensagens da conversa |
| `DELETE` | `/api/v1/conversations/{id}` | Apaga conversa + mensagens (`204`) |

Item da lista:

```json
{
  "id": "uuid",
  "title": null,
  "created_at": "2026-07-01T12:00:00+00:00",
  "updated_at": "2026-07-01T12:05:00+00:00"
}
```

Resposta de `GET /conversations/{id}` (últimas 20 mensagens):

```json
{
  "conversation_id": "uuid",
  "messages": [
    { "id": "uuid", "role": "user", "content": "Olá!", "created_at": "..." },
    { "id": "uuid", "role": "assistant", "content": "Oi! Tudo bem?", "created_at": "..." }
  ]
}
```

`role` ∈ `user` | `assistant` | `system`. `404` se a conversa não existir ou
não pertencer ao usuário (mesmo status para ambos os casos — não vazando
existência de recursos alheios).

## 5. Skills

| Método | Rota | Autenticação |
|---|---|---|
| `GET` | `/api/v1/skills` | Pública |
| `GET` | `/api/v1/skills/{name}` | Pública |

Lista (discovery — só nome/descrição):

```json
[
  {
    "name": "news",
    "description": "Pesquisa e resume notícias atuais.",
    "version": "1.0.0",
    "tools": [{ "name": "search_news" }]
  }
]
```

Detalhe inclui `instructions` (conteúdo não confiável — o app deve exibir
como texto, **nunca** executar). `404` para skill inexistente.

> Para a UI do mobile, o endpoint de lista é suficiente; detalhes raramente
> são necessários na tela.

## 6. Memória (explícita e editável)

| Método | Rota | Parâmetros |
|---|---|---|
| `GET` | `/api/v1/memory?limit=100` | Lista memórias |
| `GET` | `/api/v1/memory/{id}` | Uma memória |
| `POST` | `/api/v1/memory?key=...&value=...` | **Upsert por chave** (`201`) |
| `DELETE` | `/api/v1/memory/{id}` | Remove (`204`) |

⚠️ `POST /memory` recebe `key` e `value` como **query parameters** (não body):

```
POST /api/v1/memory?key=comida_favorita&value=pizza
```

Item:

```json
{
  "id": "uuid",
  "key": "comida_favorita",
  "value": "pizza",
  "created_at": "...",
  "updated_at": "..."
}
```

O app deve expor edição/exclusão explícita ao usuário — o backend **não**
salva informações sensíveis automaticamente.

## 7. Tarefas e lembretes

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/v1/tasks?include_completed=false&limit=100` | Lista (`limit` 1–500) |
| `POST` | `/api/v1/tasks?title=...&description=...&due_date=...&is_recurring=...` | Cria (`201`) |
| `GET` | `/api/v1/tasks/{id}` | Uma tarefa |
| `PUT` | `/api/v1/tasks/{id}?title=...&description=...&due_date=...&is_recurring=...&is_completed=...` | Atualiza (só campos enviados) |
| `DELETE` | `/api/v1/tasks/{id}` | Remove (`204`) |
| `GET` | `/api/v1/tasks/due-reminders` | Lembretes vencidos (app dispara notificação local) |
| `POST` | `/api/v1/tasks/{id}/notification-sent` | Marca notificação como processada (`204`) |

⚠️ `POST /tasks` e `PUT /tasks/{id}` recebem os campos como **query
parameters**, não JSON body.

Item de tarefa:

```json
{
  "id": "uuid",
  "title": "Estudar Python",
  "description": "FastAPI e SQLAlchemy",
  "due_date": "2026-07-02T15:00:00+00:00",
  "is_recurring": false,
  "is_completed": false,
  "notification_sent": false,
  "created_at": "...",
  "updated_at": "..."
}
```

Regras:

- `due_date` no passado → `400` ("A data de vencimento não pode estar no passado.").
- Datas sem timezone são assumidas como UTC.
- O backend **não** envia notificações push: o app consulta
  `/tasks/due-reminders`, dispara a notificação local e depois chama
  `/tasks/{id}/notification-sent`.

### Fluxo de notificação local sugerido (mobile)

1. Timer em background/foreground consulta `GET /api/v1/tasks/due-reminders`.
2. Para cada item, dispara `Notification` local com `title` e `description`.
3. Chama `POST /api/v1/tasks/{id}/notification-sent` para não repetir.

## 8. Diagnóstico (públicos)

### `GET /api/v1/health`

```json
{ "status": "ok", "service": "gabizinha-ai-backend", "environment": "production", "api_prefix": "/api/v1" }
```

Use no splash screen / verificação de conectividade. Leve e sem dependências.

### `GET /api/v1/health/detailed`

Retorna `status` (`healthy` | `degraded`) e `dependencies` (database, provedores
configurados). Sem segredos. Bom para tela de "status do serviço" em settings.

### `GET /api/v1/providers`

```json
{ "provider": "nvidia", "model": "meta/llama-3.1-70b-instruct", "configured": true, "ai_provider": "nvidia" }
```

Nunca expõe chaves. Pode ser exibido em settings do app.

## 9. Autenticação em resumo (para o client)

```
1. POST /auth/register  (primeiro acesso)
2. POST /auth/login     → access_token
3. Salvar token com segurança (expo-secure-store / react-native-keychain)
4. Todas as rotas protegidas: Authorization: Bearer <token>
5. Em 401 → tentar refresh (relogin) → se falhar, tela de login
6. Em 429 → backoff (retry após ~60s)
7. Logout → descartar token local
```

## 10. Limites e regras que o app deve respeitar

| Limite | Valor | Origem |
|---|---|---|
| Mensagem de chat | 1–4000 chars | `CHAT_MAX_INPUT_TOKENS` / schema |
| Rate limit | 60/min por IP | `RATE_LIMIT` |
| Expiração do token | 60 min (padrão) | `ACCESS_TOKEN_EXPIRE_MINUTES` |
| Tarefas por listagem | 1–500 (padrão 100) | query `limit` |
| Ciclos de tool calling | 5 por turno | `CHAT_MAX_TOOL_CYCLES` (servidor) |

## 11. O que o mobile NÃO deve fazer

- ❌ Enviar `NVIDIA_API_KEY`, `NEWS_API_KEY` etc. no app — elas vivem só no servidor.
- ❌ Executar `instructions` de Skills como código — são texto não confiável.
- ❌ Assumir que `404` significa "não existe": pode ser "não pertence a você".
- ❌ Enviar `provider` fixo do cliente sem necessidade — deixe `null` e use o padrão do servidor.
- ❌ Guardar o token em AsyncStorage sem criptografia — use secure storage.

## 12. Exemplo mínimo de chamada (PowerShell)

```powershell
$base = "http://localhost:8000/api/v1"

# Login
$login = Invoke-RestMethod -Uri "$base/auth/login" -Method Post `
  -ContentType "application/json" `
  -Body (@{ username = "meuusuario"; password = "MinhaSenha123" } | ConvertTo-Json)
$h = @{ Authorization = "Bearer $($login.access_token)" }

# Chat
$resp = Invoke-RestMethod -Uri "$base/chat" -Method Post -Headers $h `
  -ContentType "application/json" `
  -Body (@{ message = "Olá, Gabizinha!"; conversation_id = $null } | ConvertTo-Json)
$resp.message
```
