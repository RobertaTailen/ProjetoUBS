# Fluxo de Function Calling

Distinguir: contrato nativo `tools/tool_calls`, alternativa de solicitação em JSON Schema e roteiro simulado. Após a mudança autorizada, **Llama 3.2 1B Instruct** passou a ser avaliado localmente. O pedido nativo inicial não solicitou a ferramenta esperada; a alternativa estruturada produziu plano válido e já completou uma leitura controlada com resposta canônica. Isso não representa suporte nativo a Tool Calling. [Configuração e resultados reais](02-validacao-llm-real.md).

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

No adaptador nativo, a primeira rodada usa `tools/tool_calls`. A segunda é uma chamada separada de resposta em JSON Schema, com resultados delimitados como dados; não mantém um histórico contínuo com mensagens `role=tool`. O adaptador alternativo usa JSON Schema também para solicitar as leituras. A execução real desta fase usa essa alternativa, com schemas Pydantic e executor Python; o transporte nativo permanece sem aprovação para Llama. Não se infere compatibilidade a partir dos testes HTTP simulados.

O prompt `ferramentas-v1` separa instruções, data local do backend, mensagem e resultados como dados. Exemplos do prompt são desenvolvimento, separados do corpus de avaliação. Emergência, dados alheios, manipulação, clínica e pedidos de escrita são barrados antes de planejar. A verificação de permissões é repetida na execução, mesmo que o catálogo tenha sido filtrado.

Configuração de ferramentas: desligadas por padrão; somente `AGENDAUBS_DEMO=1`, provedor `simulado` e modo de avaliação. Pedir provedor real não ativa o fluxo enquanto os gates estão pendentes. Nenhum parâmetro HTTP muda provedor, catálogo ou identidade.
