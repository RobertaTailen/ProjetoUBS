# Planejamento da Fase 06 — MCP, sem implementação

Uma fase futura poderá expor as sete leituras do Tool Registry por um adaptador de transporte local, reutilizando Tool Executor e serviços controlados. Este plano não instala SDK, servidor MCP, agente externo ou novas ferramentas.

| Tema | Condição futura |
|---|---|
| transporte | loopback, ciclo de vida explícito, limites de mensagem/tempo/concorrência, sem shell ou arquivos arbitrários |
| identidade | autenticação institucional ou credencial local com finalidade; nunca aceitar titular/perfil ditado pelo modelo |
| autorização | matriz por ferramenta e agente, menor privilégio, vínculo resolvido no backend a cada chamada |
| contratos | schemas estritos versionados, erros estáveis, compatibilidade REST/FHIR preservada |
| segurança | guardrails antes/depois, dados mínimos, isolamento e revisão independente de emergência e injeção |
| observabilidade | correlação técnica sem conteúdo pessoal, auditoria obrigatória e agregados autorizados |
| avaliação | código congelado, corpus externo realmente independente, falhas/transporte/isolamento e limites de recursos |
| escritas | continuam bloqueadas; futura autorização específica, proposta imutável, confirmação humana, idempotência, revalidação e transação |

Gates B e C não são aprovados pelo funcionamento determinístico. A Fase 06 não deve ser iniciada ou liberada por esta entrega.
