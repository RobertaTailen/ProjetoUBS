# Arquitetura de agentes e decisões

Incremento experimental do monólito FastAPI/SQLite. Contexto C4: paciente, profissional e gerente usam o mesmo EloSaúde; recepção, ACS e integração preservam seus fluxos anteriores. Contêineres: navegador → API em um processo → SQLite; LM Studio opcional na mesma máquina apenas no harness. Não há novo serviço, framework de agentes ou MCP.

## C4 nível 1 — contexto

```mermaid
flowchart LR
  P[Paciente] --> S[EloSaúde]
  T[Profissional e gerente] --> S
  R[Recepção e ACS: fluxos anteriores] --> S
  I[Integrador] -- FHIR somente leitura --> S
  H[Avaliador local com dados sintéticos] --> S
```

## C4 nível 2 — contêineres

```mermaid
flowchart LR
  B[Telas HTML e JavaScript] -- REST JSON e Bearer --> A[FastAPI: um processo, agentes opcionais]
  A --> D[(SQLite)]
  H[Harness Python experimental] -- HTTP em loopback --> L[LM Studio local]
  H --> F[Fixtures sintéticas em memória]
```

## C4 nível 3 — componentes

```mermaid
flowchart TD
  T[Portais existentes] --> S[Serviços: identidade autenticada e auditoria]
  S --> G[Emergência e guardrails globais]
  G --> O[Orquestrador: contexto por solicitação e prazo]
  O --> R[Intelligent Router existente]
  R --> A[Registro fixo de agentes e contratos]
  A --> AG[Agendamento]
  A --> CO[Conhecimento]
  A --> GE[Gestão]
  AG --> E[Tool Registry e Executor existentes]
  CO --> E
  GE --> E
  E -- capacidade limitada --> B[Adaptador de serviços: vínculo, query_only]
  B --> D[(SQLite sintético)]
  E --> P[Resposta canônica: cartões e fontes]
  O --> M[Métricas técnicas agregadas]
  R -. somente harness experimental .-> L[Seletor local opcional]
```

| ADR | Decisão | Consequência |
|---|---|---|
| 40 | agentes são responsabilidades determinísticas registradas | nenhuma instância obrigatória de LLM por agente; êxito não comprova autonomia generativa |
| 41 | reutilizar router, parâmetros, registro e executor | especialização acrescenta política por domínio, sem copiar o roteador |
| 42 | contexto efêmero por solicitação | identidade do backend, sem memória persistente ou compartilhamento entre usuários |
| 43 | colaboração de até dois agentes distintos e duas leituras distintas, sequenciais | orçamento único, sem recursão ou conversa livre; pedidos maiores exigem esclarecimento |
| 44 | validar plano inteiro antes de executar leituras | um domínio proibido impede execução parcial autorizada que pudesse disfarçar recusa |
| 45 | apresentação canônica, sem geração no aplicativo | fontes e cartões derivam de saídas validadas; disponibilidade de LLM não altera gates |
| 46 | métricas sem texto ou resultados pessoais | agregação por origem/agente e fluxo técnico sem raciocínio privado; P95 amostral limitado |
| 47 | avaliação externa vinculada ao código congelado | hash do corpus e commit registrados; arquivo externo não prova independência |
| 48 | novo modo desabilitado por padrão e limitado à demonstração explícita | fluxos atuais permanecem; sem liberação generativa, escrita ou produção |

Requisitos e critérios serão rastreados em [testes e rastreabilidade](12-testes-regressao.md). Gate C segue pendente; decisões não aprovam modelo, emergência ou implantação.
