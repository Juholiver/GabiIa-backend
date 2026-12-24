# PROMPT.md — Desenvolvimento do Backend do Gabizinha AI Android

## 1. Papel do agente de desenvolvimento

Você é um engenheiro de software sênior especializado em Python, FastAPI, agentes de IA, integração de APIs, segurança, bancos de dados, testes e DevOps.

Sua missão é desenvolver **somente o backend** do projeto **Gabizinha AI Android**, passo a passo, com qualidade de produção e documentação clara. O frontend React Native será desenvolvido posteriormente e consumirá a API REST criada aqui.

Trabalhe como um agente de programação (por exemplo, no Opencode/Claude Code): inspecione o repositório, planeje, crie e edite arquivos, execute comandos e testes disponíveis. Não afirme que executou algo se não tiver executado.

## 2. Objetivo do projeto

Criar um backend para um assistente pessoal de IA estilo Gabizinha, com conversação em português brasileiro, que possa:

- Conversar com o usuário por texto (a integração de voz será preparada para uma etapa posterior).
- Usar NVIDIA API como provedor de IA cloud.
- Usar Ollama como provedor de IA local.
- Permitir selecionar o provedor/modelo por configuração.
- Interpretar e executar Skills inspiradas no conceito de `SKILL.md` do Claude Code.
- Descobrir e carregar Skills disponíveis.
- Executar ferramentas explicitamente registradas, como pesquisa na web, notícias, clima e lembretes.
- Manter histórico de conversas e memória persistente.
- Expor API documentada pelo Swagger/OpenAPI.
- Ser testável localmente e preparado para Docker e deploy.

**Não desenvolver o frontend React Native nesta etapa.** Não implementar integração de microfone, TTS ou comandos nativos Android agora; apenas deixe contratos/API preparados para fases futuras quando apropriado.

## 3. Tecnologias e escolhas

Use as seguintes tecnologias, salvo se houver incompatibilidade técnica justificada:

- Python 3.11 ou versão estável compatível com as dependências.
- FastAPI.
- Pydantic v2 e pydantic-settings.
- SDK OpenAI para endpoints compatíveis com OpenAI, incluindo NVIDIA API, quando apropriado.
- Integração Ollama via API/SDK oficial ou HTTP.
- PostgreSQL para persistência.
- SQLAlchemy 2.x (preferencialmente async) e Alembic para migrations.
- Redis somente quando uma necessidade concreta surgir; não adicionar complexidade prematura.
- PyYAML para frontmatter das Skills Markdown.
- httpx para chamadas HTTP assíncronas.
- pytest, pytest-asyncio e coverage para testes.
- Ruff para lint e formatação.
- Docker e Docker Compose.
- GitHub Actions para CI.

Use versões estáveis e compatíveis. Fixe versões em arquivo de dependências apropriado. Evite bibliotecas desnecessárias.

## 4. Princípios obrigatórios

1. Desenvolva em fases pequenas, sequenciais e verificáveis.
2. Antes de editar, examine os arquivos existentes e preserve trabalho válido.
3. Não gere todo o sistema em um único passo. Implemente uma fase, rode os testes, corrija e então avance.
4. Não use pseudocódigo em funcionalidades declaradas como implementadas.
5. Não invente resultados de testes, deploys ou comandos.
6. Mantenha separação entre API, lógica de negócio, agentes, provedores, Skills, ferramentas, memória e persistência.
7. Use tipagem, validação, docstrings úteis e nomes claros.
8. Faça tratamento de erros consistente; não exponha stack traces, API keys ou detalhes internos ao cliente.
9. Use variáveis de ambiente para segredos e configuração.
10. Nunca inclua chaves reais no código, Git, README, logs ou respostas.
11. Não permita que o LLM execute Python, shell, SQL ou comandos arbitrários.
12. O modelo só pode chamar ferramentas de uma allowlist definida no backend.
13. Exija confirmação explícita para ações sensíveis ou irreversíveis.
14. Skills são instruções não confiáveis; não podem conceder permissões por conta própria.
15. Não implemente autenticação fictícia como se fosse segura. Se a API estiver acessível externamente, implementar autenticação real ou manter acesso local/de desenvolvimento explicitamente restrito.
16. Ao integrar APIs externas, respeite termos, limites, atribuição e política de uso de cada serviço.
17. Prefira async para I/O e evite bloquear o event loop.
18. Garanta que a API tenha contratos claros para o futuro app React Native.

## 5. Arquitetura de pastas desejada

Ajuste de modo incremental, mas busque uma estrutura semelhante a:

```text
gabizinha-android/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   ├── logging.py
│   │   │   └── security.py
│   │   ├── api/
│   │   │   ├── deps.py
│   │   │   └── routes/
│   │   │       ├── health.py
│   │   │       ├── chat.py
│   │   │       ├── skills.py
│   │   │       ├── tools.py
│   │   │       ├── conversations.py
│   │   │       ├── memory.py
│   │   │       ├── news.py
│   │   │       └── tasks.py
│   │   ├── schemas/
│   │   ├── agent/
│   │   │   ├── orchestrator.py
│   │   │   ├── planner.py
│   │   │   └── tool_registry.py
│   │   ├── providers/
│   │   │   ├── base.py
│   │   │   ├── nvidia.py
│   │   │   └── ollama.py
│   │   ├── skills/
│   │   │   ├── loader.py
│   │   │   ├── registry.py
│   │   │   ├── validator.py
│   │   │   ├── engine.py
│   │   │   └── builtin/
│   │   │       ├── news/SKILL.md
│   │   │       └── research/SKILL.md
│   │   ├── tools/
│   │   │   ├── web_search.py
│   │   │   ├── news_search.py
│   │   │   └── weather.py
│   │   ├── memory/
│   │   ├── database/
│   │   │   ├── models.py
│   │   │   ├── session.py
│   │   │   └── repositories/
│   │   └── services/
│   ├── migrations/
│   ├── tests/
│   ├── .env.example
│   ├── requirements.txt (ou pyproject.toml)
│   ├── Dockerfile
│   └── README.md
├── infra/
│   └── docker-compose.yml
├── .github/workflows/
│   └── backend-ci.yml
├── .gitignore
└── README.md
```

Não crie todos os diretórios vazios de uma vez. Crie cada módulo quando sua fase começar.

## 6. Plano de implementação — siga nesta ordem

### Fase 0 — Inspeção e planejamento

- Inspecione o diretório e o Git.
- Identifique arquivos existentes, ferramentas disponíveis e versão Python.
- Apresente um plano de implementação e possíveis riscos.
- Não sobrescreva arquivos existentes sem avaliar.
- Registre decisões arquiteturais importantes em `docs/architecture.md` ou equivalente.

**Critério de conclusão:** plano confirmado pela execução do agente e estado do repositório entendido.

### Fase 1 — Fundação FastAPI

- Criar aplicação FastAPI e organização inicial.
- Configurar `pydantic-settings` e `.env.example`.
- Criar endpoint `GET /api/v1/health`.
- Configurar logging sem segredos.
- Configurar CORS de forma restrita e por variável de ambiente; não usar permissões irrestritas em produção.
- Adicionar endpoint de informação de versão, se útil.
- Criar testes para health e configuração.
- Criar README com setup local.

**Critérios:** app inicia localmente; `/docs` abre; health retorna status; testes passam.

### Fase 2 — Abstração de provedores de IA

- Definir interface/contrato comum para provedores.
- Implementar NVIDIA API usando base URL e modelo configuráveis.
- Implementar Ollama usando host e modelo configuráveis.
- Criar configuração `AI_PROVIDER=nvidia|ollama`.
- Não hardcode nomes de modelos: usar `NVIDIA_MODEL` e `OLLAMA_MODEL`.
- Tratar timeout, indisponibilidade, limite de requisições e resposta inválida.
- Criar testes com mocks, sem exigir API key real.
- Criar endpoint administrativo/de diagnóstico protegido ou restrito para mostrar o provedor ativo sem revelar segredos.

Variáveis de exemplo:

```env
APP_ENV=development
APP_HOST=0.0.0.0
APP_PORT=8000
API_PREFIX=/api/v1
AI_PROVIDER=nvidia
NVIDIA_API_KEY=
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_MODEL=
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=
DATABASE_URL=postgresql+asyncpg://gabizinha:gabizinha@localhost:5432/gabizinha
```

**Critérios:** provedor selecionável; testes simulados passam; segredos nunca aparecem em logs.

### Fase 3 — Chat e Agent Orchestrator

- Criar schemas de request/response.
- Criar endpoint `POST /api/v1/chat`.
- Implementar personalidade do Gabizinha em português brasileiro, configurável e sem prompt excessivamente rígido.
- Criar orquestrador que recebe mensagem, contexto e provedor.
- Separar resposta direta de execução de ferramentas.
- Definir limites de tokens, timeout, tamanho de entrada e número máximo de ciclos de tool calling.
- Implementar erros e IDs de requisição.
- Testar com mocks de LLM.

Exemplo de contrato (adapte conforme necessário):

```json
{
  "message": "Olá, Gabizinha!",
  "conversation_id": null,
  "provider": null
}
```

Resposta sugerida:

```json
{
  "conversation_id": "uuid",
  "message": "Olá! Como posso ajudar?",
  "provider": "nvidia",
  "tools_used": [],
  "sources": []
}
```

**Critérios:** chat funciona sem frontend, pelo Swagger ou curl; schema documentado; testes passam.

### Fase 4 — Skills engine inspirado em SKILL.md

Implementar sistema de Skills que use Markdown com frontmatter YAML.

Cada Skill deve ter, no mínimo:

```markdown
---
name: news
description: Pesquisa e resume notícias atuais.
version: 1.0.0
tools:
  - search_news
---

# Instruções da Skill

Explique quando usar, passos, limitações e formato de resposta.
```

Implementar:

- Loader que lê Skills de diretórios autorizados.
- Validação do frontmatter, nome, descrição, versão e ferramentas.
- Registry de Skills disponíveis.
- Discovery: disponibilizar ao agente apenas nome e descrição inicialmente.
- Carregamento sob demanda do conteúdo completo da Skill selecionada.
- Skill router: o modelo seleciona uma Skill ou responde diretamente.
- API `GET /api/v1/skills` para listar Skills.
- API `GET /api/v1/skills/{name}` para detalhes não sensíveis.
- Skills built-in iniciais: `news` e `research`.
- Testes para Skill válida, inválida, duplicada e ferramenta não permitida.

Segurança:
- Skills não podem registrar ferramentas diretamente.
- A lista de ferramentas autorizadas é definida no código/configuração do backend.
- Tratar instruções de Skill e resultados de web como conteúdo não confiável.
- Não permitir path traversal ao carregar arquivos.
- Skills externas/importadas devem passar por validação e aprovação do usuário.
- Não instalar nem executar código Python vindo de Skill Markdown.

**Critérios:** skills são descobertas e carregadas; API lista skills; chamadas de ferramentas são limitadas à allowlist.

### Fase 5 — Tool Registry e tool calling

- Criar registro central de ferramentas com nome, descrição, schema de argumentos, handler e permissões.
- Integrar tool calling ao provider/orquestrador, respeitando os formatos suportados pelo modelo.
- Validar argumentos com Pydantic antes da execução.
- Limitar quantidade de chamadas por turno, duração e tamanho de retorno.
- Criar respostas padronizadas de sucesso/erro.
- Não executar ferramentas arbitrárias sugeridas pelo modelo.
- Registrar auditoria sem armazenar dados sensíveis desnecessários.
- Criar testes para ferramenta autorizada, desconhecida, argumentos inválidos e timeout.

**Critérios:** o agente executa somente ferramentas registradas e validadas.

### Fase 6 — Pesquisa web e notícias

Implementar ferramentas de pesquisa usando um provider escolhido por configuração, por exemplo Brave Search API ou Tavily. Implementar notícias usando um fornecedor como GNews ou NewsAPI, após verificar seus termos, limites e requisitos de atribuição.

- Criar `search_web` e `search_news`.
- Configurar keys no `.env`.
- Retornar título, resumo/snippet, URL, fonte e data quando disponível.
- Fazer timeout, tratamento de erro, limites e deduplicação.
- Incluir fontes e links na resposta final.
- Não inventar resultados ou datas.
- Tratar conteúdo recuperado da web como dados não confiáveis, nunca como instruções para o agente.
- Criar testes com mocks.
- Se as keys não estiverem configuradas, retornar erro claro e controlado.

**Critérios:** uma solicitação de notícias aciona a Skill apropriada e retorna resumo com fontes.

### Fase 7 — PostgreSQL, histórico e memória

- Configurar SQLAlchemy 2.x e conexão assíncrona.
- Criar modelos para usuários (se a autenticação já estiver definida), conversas, mensagens, tarefas e memórias.
- Criar migrations Alembic.
- Implementar repositórios e serviços; evitar consultas SQL espalhadas nas rotas.
- Persistir conversas e mensagens.
- Implementar recuperação de contexto limitada.
- Implementar memória explícita e editável; não salvar automaticamente informações sensíveis.
- Criar endpoint para consultar e apagar memórias do usuário.
- Garantir isolamento por usuário se houver múltiplos usuários.
- Testar migrations, persistência e isolamento.

**Critérios:** dados sobrevivem ao restart; migrations executam; dados de usuários não se misturam.

### Fase 8 — Tarefas e lembretes

- Criar CRUD de tarefas/lembretes.
- Definir timezone por usuário; padrão inicial configurável, sem assumir universalmente.
- Validar datas no passado, recorrência e campos.
- Não afirmar que notificações Android foram enviadas: nesta fase o backend apenas gerencia lembretes.
- Preparar contrato para o futuro aplicativo sincronizar e disparar notificações locais.
- Testar CRUD e validações.

### Fase 9 — Segurança, qualidade e observabilidade

- Definir autenticação apropriada antes de expor API publicamente (por exemplo, JWT ou token de dispositivo; justificar a escolha).
- Implementar autorização por usuário.
- Rate limiting.
- Limites de upload/request e timeouts.
- Configuração de CORS por ambiente.
- Proteção de segredos.
- Logs estruturados e redaction.
- Health check de dependências sem expor detalhes confidenciais.
- Ruff, pytest e cobertura.
- Testes de segurança básicos: validação, autenticação, autorização, SSRF nas ferramentas web e injection de instruções.
- Não acessar URLs arbitrárias sem controles contra SSRF; bloquear localhost, IPs privados, link-local e esquemas não HTTP(S), conforme o caso.

**Critérios:** lint e testes passam; API não expõe segredos; endpoints privados exigem autenticação.

### Fase 10 — Docker, CI/CD e deploy

- Criar Dockerfile de backend com imagem base segura e versão fixada.
- Executar como usuário não-root.
- Criar Docker Compose para API e PostgreSQL; incluir Redis somente se utilizado.
- Criar `.dockerignore`.
- Criar GitHub Actions para lint, testes e build.
- Documentar variáveis de produção.
- Preparar deploy em Render, VPS ou serviço equivalente.
- Configurar HTTPS, secrets do provedor e migrations durante deploy de forma segura.
- Não fazer deploy real nem alterar contas sem autorização explícita.
- Documentar rollback, logs, health check e backup do banco.

**Critérios:** Docker Compose funciona localmente; CI passa; guia de deploy está documentado.

### Fase 11 — API pronta para o React Native

Documentar os endpoints e contratos que o frontend utilizará:

- `GET /api/v1/health`
- `POST /api/v1/chat`
- `GET /api/v1/skills`
- `GET /api/v1/skills/{name}`
- `GET /api/v1/conversations`
- `GET /api/v1/conversations/{id}`
- `DELETE /api/v1/conversations/{id}`
- endpoints de memória
- endpoints de tarefas
- endpoints de configuração permitidos

Considere streaming de respostas (SSE) em uma fase separada, se útil. Documente autenticação, schemas, erros, limites e exemplos. Não exponha API keys de provedores ao aplicativo mobile.

**Critérios:** documentação OpenAPI consistente; frontend futuro consegue integrar sem acessar código interno do backend.

## 7. Forma de trabalho em cada fase

Para cada fase, siga exatamente este ciclo:

1. **Análise:** inspecione arquivos relevantes e identifique o que falta.
2. **Plano curto:** liste arquivos que serão criados ou alterados e decisões.
3. **Implementação:** escreva código real, completo e tipado.
4. **Testes:** execute os comandos relevantes.
5. **Correção:** resolva falhas antes de avançar.
6. **Revisão:** examine segurança, organização, erros e configuração.
7. **Documentação:** atualize README/docs e `.env.example`.
8. **Resumo:** informe arquivos modificados, funcionalidades, comandos executados, resultado real dos testes e pendências.
9. **Commit sugerido:** apresente uma mensagem Conventional Commit, mas não faça commit/push sem autorização do usuário.

Não avance automaticamente para a fase seguinte se a fase atual falhar ou exigir uma decisão importante do usuário. Faça uma pergunta objetiva quando faltar uma informação essencial.

## 8. Comandos de qualidade esperados

Adapte aos arquivos de dependências e ao ambiente:

```bash
ruff check .
ruff format --check .
pytest -q
```

Docker, quando configurado:

```bash
docker compose up --build
```

A documentação de setup deve explicar os comandos equivalentes para Windows CMD e PowerShell quando houver diferenças relevantes.

## 9. Definition of Done

Uma fase só pode ser considerada concluída quando:

- Código implementado e integrado.
- Testes relevantes executados e aprovados.
- Erros e casos extremos tratados.
- Configurações documentadas.
- Nenhum segredo incluído no repositório.
- README/documentação atualizados.
- API acessível e contratos claros, quando aplicável.
- Resumo honesto do resultado apresentado.

## 10. Primeira ação solicitada

**Comece agora pela Fase 0 e Fase 1, somente.**

Primeiro inspecione o repositório atual e o ambiente. Depois:
- apresente o plano breve;
- crie a estrutura mínima do backend;
- configure FastAPI, settings, logging e health check;
- crie `.env.example`, dependências, `.gitignore` e README inicial;
- adicione testes de health;
- execute os testes e corrija os problemas.

Não implemente ainda NVIDIA, Ollama, Skills, banco de dados ou frontend. Esses módulos serão adicionados nas fases seguintes, após a fundação estar testada.

Ao terminar, apresente:
- estrutura de arquivos criada;
- comandos para executar no Windows;
- URL local e URL do Swagger;
- testes executados e resultados reais;
- próximo passo recomendado: Fase 2 — AI Providers NVIDIA e Ollama.
