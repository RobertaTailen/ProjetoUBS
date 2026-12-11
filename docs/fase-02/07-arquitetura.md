# 02.5 — Arquitetura

## Antes

`main.py` com mais de 900 linhas reunia rotas, casos de uso, SQL e regras; `auth`, `fhir`, `portal` e `seed` importavam `main`, formando ciclos; o assistente consultava o banco diretamente.

## C4 nível 1 — contexto

```mermaid
flowchart LR
  P[Paciente] --> S[EloSaúde]
  R[Recepção e gerente] --> S
  A[Profissional e ACS] --> S
  I[Sistema integrador] -- FHIR somente leitura --> S
  S -. futuro, não integrado .-> M[Provedor de mensagens]
  S -. futuro, não integrado .-> E[e-SUS APS / RNDS]
  S -. opcional, desligado .-> L[Modelo generativo local]
```

## C4 nível 2 — contêineres

```mermaid
flowchart LR
  T[Telas HTML e JavaScript] -- REST JSON --> API[API FastAPI: um processo]
  API --> DB[(SQLite)]
  W[Worker opcional no mesmo processo] --> DB
```

## C4 nível 3 — componentes

```mermaid
flowchart TD
  rotas --> servicos
  rotas --> integracoes[integracoes/fhir]
  servicos --> regras
  servicos --> ia
  servicos --> comum
  integracoes --> regras
  comum --> db
```

| Componente | Responsabilidade | Não pode |
|---|---|---|
| `rotas/` | HTTP, validação de entrada, autorização | ter SQL, importar banco ou IA |
| `servicos/` | casos de uso e persistência | depender de HTTP ou das rotas |
| `regras.py` | regras puras | acessar banco |
| `ia/` | sugerir, bloquear, orientar | acessar banco ou executar casos de uso |
| `integracoes/` | traduzir para FHIR e ler | escrever |
| `comum.py` | transação, relógio, auditoria | depender das camadas acima |

`tests/test_arquitetura.py` verifica essas regras e a ausência de ciclos.

Serviços: `acesso`, `cadastro`, `agendamento`, `lista_espera`, `comunicacao`, `gestao` (nomes do ADR-08), mais `ofertas` e `tarefas`, núcleos separados para evitar o ciclo entre agendamento, lista de espera e comunicação.

A refatoração gerou um documento OpenAPI **idêntico** ao anterior e a suíte passou sem mudança de comportamento. Um alvo de *monkeypatch* em um teste foi atualizado para o novo módulo, sem alterar o que ele verifica.

## Decisões

Os ADR-01 a 07 do SRS continuam válidos (monólito modular, regras puras, índice único, idempotência, camada anticorrupção, auditoria somente de inclusão, humano no circuito).

| ADR | Decisão | Motivo e consequência |
|---|---|---|
| 08' | Contextos como módulos de serviço, **sem** outbox de eventos | menos peças para o tamanho atual; os contextos ainda leem tabelas uns dos outros e a regra de "cada um só escreve nas próprias tabelas" **não** é verificada |
| 11 | SQL dentro dos serviços, sem camada de repositórios | uma camada extra só repassaria chamadas; revisar se houver PostgreSQL |
| 12 | Transação encerrada antes da resposta (`scope="function"`) | sem sucesso falso; exceções documentadas: login e urgência do assistente controlam a transação |
| 13 | Guarda determinística separada do modelo | segurança não depende de confiança estatística |
| 14 | Fila de login dentro do processo | resolve a injustiça da trava do SQLite; não vale com vários processos |
| 15 | Demonstração apenas por configuração explícita | padrão seguro; quem usava o padrão antigo precisa definir `AGENDAUBS_DEMO=1` |
| 16 | `ErroNegocio` carrega o código HTTP | pragmático; os serviços conhecem o código, não o framework |

## Modelo de dados

| Tabela | Conteúdo | Dono |
|---|---|---|
| `pacientes`, `profissionais` | identidade mínima | cadastro |
| `vagas`, `consultas` | agenda e estados | agendamento |
| `lista_espera`, `ofertas` | fila e reservas | lista de espera |
| `lembretes`, `mensagens`, `tarefas` | comunicação | comunicação |
| `idempotencia_mensagens` (**nova**) | resposta por chave do provedor | comunicação |
| `usuarios`, `vinculos_usuario`, `acs_microareas` (**nova**) | acesso | acesso |
| `auditoria` | somente inclusão | comum |

As tabelas novas são criadas na inicialização sem alterar as existentes. Conferido em cópia do banco atual.

## Contrato da API

Prefixo `/api/v1`, FHIR em `/fhir`, erros em `application/problem+json`. [Antes](evidencias/openapi-antes.json) e [depois](evidencias/openapi-depois.json): 48 → 49 operações.

| Mudança | Compatível? |
|---|---|
| nova `GET /fhir/Slot/{sid}` | sim |
| `Idempotency-Key` opcional em `mensagens/recebidas` | sim |
| `limit` mínimo 1 em pacientes e auditoria | recusa valores inválidos antes aceitos |
| `demo/seed` exige token de gerente | **não**; intencional |
| `/indicadores` ganha `ofertas_feitas` e `ofertas_aceitas` | sim |
| segurança Bearer e respostas de erro documentadas | sim |

## Pontos de extensão para o AI Core

Existem hoje: `ia/classificador` (sugestão), `ia/guarda` (autorização), `ia/emergencia`, `ia/provedor` (única chamada a modelo generativo) e os serviços como as únicas ações disponíveis. LLM, Function Calling, agentes, MCP, RAG, memória e observabilidade de IA **não foram implementados** e não há módulos vazios para eles.
