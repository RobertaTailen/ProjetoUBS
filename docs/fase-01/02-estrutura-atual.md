# Fase 01 — Estrutura atual

Levantamento feito em 10/12/2026 pela leitura do código. Nomes: o repositório e o enunciado usam **AgendaUBS**; a aplicação se apresenta como **EloSaúde**.

## 1. Diretórios

```
agendaubs/
  app/            API, regras, IA, persistência e front-end (static/)
  knowledge/      faq.json (5 itens) usado pelo assistente
  ml/             intencoes.csv (217 exemplos), avaliar.py, metricas.json, MODEL_CARD.md
  negocio/        business_case.py
  resultados/     saídas históricas (testes, carga, business case)
  tests/          test_api.py, test_portal.py, carga/locustfile.py
  docs/           EVOLUCAO_V2.md, PESQUISA_VICOSA.md, fase-01/ (esta fase)
  .github/        workflows/ci.yml
  Dockerfile, docker-compose.yml, iniciar_windows.bat, requirements*.txt, README.md
  agendaubs_v2.db e um backup (dados sintéticos; não usados nesta fase)
  .venv/          ambiente virtual já existente
```

| Arquivo | Linhas | Responsabilidade |
|---|---|---|
| `app/main.py` | 910 | aplicação FastAPI, transação por requisição, serviços de domínio e a maioria das rotas |
| `app/portal.py` | 133 | autosserviço do paciente, remarcação, agenda do profissional, assistente |
| `app/assistente.py` | 104 | respostas sobre o histórico, filtro clínico, recuperação TF-IDF, LLM opcional |
| `app/ia.py` | 69 | classificador de intenção |
| `app/regras.py` | 120 | regras puras (sem banco) |
| `app/db.py` | 159 | esquema SQLite e conexão |
| `app/auth.py` | 121 | PBKDF2, token HMAC, perfis |
| `app/fhir.py` | 172 | fachada FHIR R4 somente leitura |
| `app/schemas.py` | 72 | contratos de entrada (Pydantic) |
| `app/seed.py` | 186 | dados fictícios |
| `app/static/index.html`, `portal.html` | — | interfaces em HTML e JavaScript puro |

## 2. Tecnologias e dependências

- Python (3.12 no Dockerfile e no CI; 3.13.14 no `.venv` local), FastAPI, Uvicorn, SQLite (`sqlite3`, sem ORM), Pydantic, scikit-learn, FHIR R4.
- Execução: `requirements.txt` (`fastapi>=0.115`, `uvicorn[standard]>=0.30`, `scikit-learn>=1.5`, `tzdata>=2024.1`).
- Desenvolvimento: `requirements-dev.txt` (`pytest`, `httpx`, `pytest-cov`, `fhir.resources`, `locust`).
- Só há limites mínimos de versão; não há lock. Versões instaladas: [evidencias/pip_freeze.txt](evidencias/pip_freeze.txt).

## 3. Configuração

Arquivo principal: `app/main.py` (`app.main:app`).

| Variável | Padrão | Efeito |
|---|---|---|
| `AGENDAUBS_DB` | `agendaubs.db` | caminho do banco (o `.bat` usa `agendaubs_v2.db`) |
| `AGENDAUBS_DEMO` | `1` | cria contas de teste e libera `/demo/seed` |
| `AGENDAUBS_AUTO_SEED` | `1` | carrega dados fictícios em banco vazio |
| `AGENDAUBS_SECRET` | segredo fixo no código quando `DEMO=1` | assinatura do token |
| `AGENDAUBS_WORKER` | `0` | processa lembretes e ofertas a cada 5 min |
| `AGENDAUBS_URL` | `http://localhost:8000` | base dos links de confirmação |
| `AGENDAUBS_LLM`, `AGENDAUBS_LLM_MODEL` | desligado | reescrita opcional via LM Studio (`127.0.0.1:1234`, URL fixa) |
| `AGENDAUBS_CNS_SYSTEM` | `urn:agendaubs:sid:cns` | identificador CNS no FHIR |

## 4. Entidades e relacionamentos (`app/db.py`)

```mermaid
erDiagram
  pacientes ||--o{ consultas : tem
  profissionais ||--o{ vagas : oferece
  vagas ||--o{ consultas : recebe
  consultas ||--o{ lembretes : programa
  pacientes ||--o{ lista_espera : entra
  lista_espera ||--o{ ofertas : recebe
  vagas ||--o{ ofertas : oferecida
  pacientes ||--o{ mensagens : troca
  consultas ||--o{ tarefas : gera
  usuarios ||--o| vinculos_usuario : possui
```

Também existem `auditoria` (com gatilhos que bloqueiam UPDATE e DELETE) e `feedback_ia` (criada e nunca usada). A regra de uma consulta ativa por vaga é garantida por índice único parcial (`ux_consulta_vaga_ativa`).

## 5. Perfis de acesso

| Perfil | Pode (verificado no código e por API) |
|---|---|
| `gerente` | tudo da recepção, profissionais, agendas, indicadores, auditoria, lembretes, FHIR, mensagens |
| `recepcao` | pacientes, vagas, consultas, lista de espera, tarefas, leitura FHIR |
| `acs` | somente faltosos |
| `integracao` | lembretes, mensagens recebidas, leitura FHIR |
| `paciente` | próprias consultas, vagas, lista de espera, ofertas, assistente |
| `profissional` | própria agenda |
| anônimo | login, link `/confirmacoes/{token}`, `/demo/seed`, `/fhir/metadata`, páginas e Swagger |

## 6. Endpoints (41 caminhos, 48 operações — extraídos do OpenAPI em execução)

| Grupo | Operações |
|---|---|
| Autenticação | `POST /auth/login`, `GET /auth/eu` |
| Cadastros | `POST·GET /pacientes`, `GET /pacientes/{id}`, `POST·GET /profissionais` |
| Agenda | `POST /agendas`, `GET /vagas` |
| Consultas | `POST·GET /consultas`, `GET /consultas/{id}`, `POST /consultas/{id}/cancelamento`, `/presenca`, `/remarcacao` |
| Link do paciente | `GET·POST /confirmacoes/{token}` |
| Lista de espera | `POST·GET /lista-espera`, `GET /ofertas/{id}`, `POST /ofertas/{id}/aceite`, `/recusa` |
| Lembretes e IA | `POST /jobs/lembretes`, `GET /lembretes`, `POST /mensagens/recebidas`, `GET /tarefas`, `POST /tarefas/{id}/conclusao` |
| Gestão | `GET /indicadores`, `/faltosos`, `/auditoria`, `POST /demo/seed` |
| Portal | `GET·POST /portal/consultas`, `GET /portal/vagas`, `POST /portal/consultas/{id}/acao`, `/remarcacao`, `GET·POST /portal/lista-espera`, `POST /portal/ofertas/{id}/{acao}`, `POST /portal/assistente`, `GET /profissional/agenda` |
| FHIR (`/fhir`) | `metadata`, `Patient/{id}`, `Practitioner/{id}`, `Schedule/{id}`, `Slot`, `Appointment`, `Appointment/{id}` |

Prefixo `/api/v1`, exceto FHIR.

## 7. Regras de negócio

| Regra | Descrição | Onde | Teste |
|---|---|---|---|
| RN-01 | uma consulta ativa por vaga | `main.py:239-243`, índice em `db.py` | ct010, ct010b |
| RN-02 | uma consulta ativa por tipo de profissional por dia | `main.py:252-261` | ct012 |
| RN-03 | só vagas futuras | `main.py:236` | ct013 |
| RN-04 | lembretes 48h e 24h | `regras.py:41-47` | ct020, ct021 |
| RN-05 | oferta à lista só com 24h ou mais | `regras.py:50-52` | ct033 |
| RN-06 | ordem: prioridade e data de entrada | `main.py:298` | ct030 |
| RN-07 | presença desde 30 min antes; falta depois do horário | `regras.py:61-65` | ct040 |
| RN-08 | absenteísmo = faltas ÷ (presenças + faltas) | `regras.py:75-77` | ct050 |
| RF-031 | oferta vale 2h | `regras.py:28` | ct032 |
| ADR-07 | IA só age com confiança alta | `ia.py:26`, `main.py:733-748` | ct101–ct105 |

Estados: `AGENDADA → CONFIRMADA → COMPARECEU | FALTOU | CANCELADA` (`regras.py:17-23`).

## 8. Classificação dos componentes

| Componente | Situação | Observação |
|---|---|---|
| API REST e persistência SQLite | Implementado | ver AU-01 |
| Autenticação e perfis | Implementado (nível de demonstração) | sem gestão de usuários, revogação ou limite de tentativas |
| Gestão de usuários | Não implementado | contas só por demo e seed |
| Portal do paciente | Implementado | |
| Portal da recepção | Parcialmente implementado | tela sem cadastro nem consulta de pacientes |
| Portal do profissional | Implementado | |
| Portal do gestor | Implementado | |
| Portal do ACS | Parcialmente implementado | sem recorte por microárea do agente |
| Lista de espera e ofertas | Implementado | ver AU-10 |
| Lembretes | Simulado | gera texto; não envia |
| WhatsApp/SMS | Não implementado | entrada simulada por API |
| Worker periódico | Implementado, não validado | desligado por padrão; sem teste |
| Classificador de intenção (ML) | Implementado | dados sintéticos; ver AU-02 |
| Assistente virtual | Implementado | regras e recuperação lexical |
| RAG | Parcialmente implementado | TF-IDF sobre 5 itens; sem embeddings, chunking ou geração fundamentada |
| LM Studio | Parcialmente implementado, não validado com modelo real | reescrita opcional, não exibida na interface |
| FHIR R4 leitura | Implementado | modelos validados em teste; sem homologação |
| Auditoria | Implementado para escritas | leituras não são registradas |
| Observabilidade | Parcialmente implementado | `X-Request-ID` não chega aos logs (AU-22) |
| Agentes, orquestrador, Function Calling, MCP, ontologia, memória | Não implementado | |
| Docker e Compose | Não validado | Docker não está instalado nesta máquina |
| CI (GitHub Actions) | Não validado | não há repositório Git; passos equivalentes rodados localmente |

## 9. Documentação e Git

- Existem: `README.md`, `docs/EVOLUCAO_V2.md`, `docs/PESQUISA_VICOSA.md`, `ml/MODEL_CARD.md`.
- Citados no código e **ausentes**: SRS, ADRs (ADR-05, ADR-07), matriz de rastreabilidade.
- Git: **o projeto não está versionado** (`git rev-parse` falha no diretório e acima dele).
