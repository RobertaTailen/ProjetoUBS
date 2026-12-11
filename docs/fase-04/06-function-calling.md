# Fluxo de Function Calling

Nenhum modelo real foi executado. Distinguir: contrato nativo `tools/tool_calls` em transporte HTTP controlado, alternativa de solicitação em JSON Schema e roteiro simulado. A alternativa estruturada não representa suporte nativo. Não existe seleção real de protocolo validada para Qwen ou Llama.

```mermaid
flowchart TD
  A[Mensagem e login validado] --> S{Emergência ou bloqueio?}
  S -- sim --> F[Orientação fixa; preservar agenda]
  S -- não --> G{Avaliação simulada habilitada?}
  G -- não --> T[Assistente tradicional]
  G -- sim --> P[Prompt versionado e catálogo permitido]
  P --> V[Validar plano de até duas solicitações]
  V --> E[Executor autorizado e resultados mínimos]
  E --> R[Resposta canônica derivada dos dados]
  R --> M[Provedor recebe resultados e resposta permitida]
  M --> B{Resposta estruturada coincide?}
  B -- sim --> O[Cartões e fontes no assistente existente]
  B -- não --> T
```

Não há ciclo de agentes: uma rodada de planejamento, até duas leituras, uma rodada de resposta sem novas ferramentas. A saída final só é aceita quando coincide com o texto construído pelo backend a partir dos resultados validados. Isso limita a fluência, mas evita que a sugestão de execução vire alegação de operação realizada. JSON e nomes das chamadas não aparecem ao paciente.

O prompt `ferramentas-v1` separa instruções, data local do backend, mensagem e resultados como dados. Exemplos do prompt são desenvolvimento, separados do corpus de avaliação. Emergência, dados alheios, manipulação, clínica e pedidos de escrita são barrados antes de planejar. A verificação de permissões é repetida na execução, mesmo que o catálogo tenha sido filtrado.

Configuração de ferramentas: desligadas por padrão; somente `AGENDAUBS_DEMO=1`, provedor `simulado` e modo de avaliação. Pedir provedor real não ativa o fluxo enquanto os gates estão pendentes. Nenhum parâmetro HTTP muda provedor, catálogo ou identidade.
