# Arquitetura do EloSaúde AI Core

O pacote existente `app/ia/` continua sendo a fronteira de IA. O AI Core interpreta e orienta; somente os serviços existentes executam operações convencionais autorizadas. Não há agente, Function Calling ou ferramenta de escrita nesta fase.

## C4 nível 1 — contexto

```mermaid
flowchart LR
  P[Paciente] --> S[EloSaúde]
  R[Recepção, gerente, profissional e ACS] --> S
  I[Integrador] -- FHIR somente leitura --> S
  S -. texto sintético, opcional e local .-> L[LM Studio]
  S -. futuro, não integrado .-> M[Provedor de mensagens e sistemas institucionais]
```

## C4 nível 2 — contêineres

```mermaid
flowchart LR
  B[HTML e JavaScript no navegador] -- REST JSON --> A[FastAPI, um processo]
  A --> D[(SQLite)]
  W[Worker opcional no processo] --> D
  A -. HTTP em loopback .-> L[Servidor LM Studio na mesma máquina]
```

## C4 nível 3 — componentes e fronteiras

```mermaid
flowchart LR
  U[Paciente e equipe] --> T[Portais existentes]
  T --> API[FastAPI]
  G[Gerente] --> API
  API --> S[Serviços de aplicação]
  S --> DB[(SQLite)]
  S --> C[AI Core em app/ia]
  C --> E[Emergência e guardrails]
  C --> ML[Classificador tradicional]
  C --> K[FAQ institucional TF-IDF]
  C --> P[Contrato de provedor]
  P -. opcional, somente loopback .-> L[LM Studio local]
  P --> F[Provedor simulado de teste]
  C --> M[Telemetria sem texto]
```

Configuração, contratos de saída, prompts, transporte, validação, guardrails, fallback e métricas têm responsabilidades distintas. A implementação deve usar apenas módulos com comportamento executado e testado. A camada `ia` não importa banco, serviços, rotas ou `main`; o teste de arquitetura preserva essa fronteira.

O estado pessoal é lido pelo serviço com o vínculo do login e respondido de forma determinística, antes da geração. O contexto institucional do modelo contém somente trechos recuperados e identificadores de fonte. A sugestão do modelo nunca vira uma chamada de serviço. A resposta ao paciente usa textos aprovados e navegação para os formulários existentes.

## Decisões de arquitetura

ADRs 01–07 e 11–16 da documentação anterior continuam válidos. As decisões abaixo são específicas da Fase 03.

| ADR | Contexto | Decisão | Consequência |
|---|---|---|---|
| 17 — LLM local | Não há autorização para enviar dados a provedores externos | transporte limitado a loopback; sem proxies ou redirecionamentos | LM Studio indisponível mantém o fluxo tradicional; nenhum download ou carregamento automático |
| 18 — Provedores | Domínio não deve conhecer LM Studio | contrato comum de disponibilidade, geração e métricas; simulador determinístico para testes | outro adaptador pode ser adicionado sem alterar agendamento |
| 19 — Híbrido | Classificador e FAQ já funcionam sem LLM | preservar ambos, usar LLM somente para auxílio administrativo; desacordo não altera agenda | não se promete maior qualidade sem avaliação real |
| 20 — Saída estruturada | Texto livre não constitui decisão confiável | Pydantic estrito, campos obrigatórios, enumerações e validação semântica | saída inválida é descartada e usa fallback |
| 21 — Guardrails | Prompts não garantem segurança | segurança antes e depois; histórico pessoal fora do prompt; textos de resposta controlados | interpretação mais restrita e maior encaminhamento humano |
| 22 — Resiliência | Servidor e modelo podem falhar | timeout configurável, concorrência limitada e nenhuma repetição automática | portais convencionais independentes do LLM |
| 23 — Observabilidade | Gestão precisa acompanhar falhas sem ler mensagens | eventos técnicos com modelo, prompt, tempo, validação, tokens e motivo; agregados autorizados | métricas locais não equivalem a monitoramento de produção |
| 24 — Privacidade | Retenção e base legal aguardam DPO | configuração extensível com padrão pendente; nenhuma exclusão automática | política de produção continua indefinida |
| 25 — Interpretação e execução | Um modelo não pode autorizar a própria ação | AI Core sem acesso ao banco, terminal ou ferramentas; navegação e confirmação pelos fluxos existentes | ferramentas autônomas ficam para revisão futura |
| 26 — Antecipação | Consulta marcada pode coexistir com interesse em antecipar | aceitar somente vaga equivalente e mais cedo, substituindo a consulta em uma transação | falha preserva a original; outros tipos de atendimento permanecem na fila |

## Processo e fronteiras

```mermaid
flowchart TD
  A[Mensagem] --> E{Possível risco?}
  E -- sim --> O[Orientação fixa de socorro e tarefa urgente quando possível]
  E -- não --> G{Clínica, dados alheios ou manipulação?}
  G -- sim --> R[Recusa administrativa segura]
  G -- não --> H{Pergunta sobre o próprio histórico?}
  H -- sim --> L[Leitura autorizada no serviço]
  H -- não --> C[Classificador e recuperação institucional]
  C --> P{LLM habilitado e necessário?}
  P -- não --> F[Resposta tradicional]
  P -- sim --> V[Prompt delimitado, contrato e validação]
  V --> Q{Saída válida e fundamentada?}
  Q -- não --> F
  Q -- sim --> N[Orientação para formulário ou pessoa]
```

O AS-IS da UBS segue sendo hipótese; não houve entrevista ou visita. Este fluxo descreve somente o software local, com dados sintéticos.
