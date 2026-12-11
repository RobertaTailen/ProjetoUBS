# Arquitetura híbrida, C4 e ADRs

Contexto e contêineres anteriores preservados: paciente/equipe usam os portais, FastAPI é um monólito modular com SQLite; LM Studio é um processo opcional na mesma máquina. Nenhum serviço externo, agente ou MCP é acrescentado.

```mermaid
flowchart TD
  R[Rotas: identidade autenticada] --> S[Serviço de comunicação]
  S --> G[Emergência e guardrails existentes]
  G --> H[Router puro: regras e ML]
  H --> P[Parâmetros: relógio explícito e Pydantic]
  H -. somente harness experimental .-> L[Seleção JSON compacta local]
  L --> P
  P --> E[Registro e Executor existentes]
  E -- capacidade limitada --> A[Adaptador autorizado de serviços]
  A --> D[(SQLite query_only)]
  A --> K[FAQ e TF-IDF existentes]
  E --> T[Texto e cartões canônicos]
  S --> O[Auditoria e métricas agregadas]
```

| ADR | Decisão | Consequência |
|---|---|---|
| 34 | roteamento local opcional antes da inferência | mecanismos independentes e padrão desligado; nenhuma liberação de produção |
| 35 | Python extrai parâmetros, inclusive quando o modelo seleciona a leitura | schema e contexto temporal não ficam sob controle do modelo |
| 36 | renderização canônica sem geração obrigatória | nenhuma repetição literal de resposta por modelo; economia estrutural identificável |
| 37 | seleção JSON de uma opção, catálogo restrito | uma geração de até 128 tokens; não representa Tool Calling nativo |
| 38 | métricas por mecanismo e origem | uso local, avaliação determinística e real separados; não há economia contrafactual fictícia |
| 39 | inferência experimental separada da aplicação | Gates B/C permanecem necessários; aplicativo só usa a alternativa determinística em demonstração explicitamente habilitada |

As camadas anteriores são preservadas: `app/ia` não importa banco, serviços ou rotas. O executor recebe a mesma capacidade limitada de leitura; autorização e vínculo continuam no backend. O domínio não importa provedor ou modelo. Nenhuma nova ferramenta é registrada.
