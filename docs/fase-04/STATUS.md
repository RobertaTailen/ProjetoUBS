# STATUS — Fase 04

Em execução em 11/12/2026. Branch `feature/ai-tool-calling`; origem: `feature/ai-core-llm`, commit `930e19d`.

| Atividade | Situação |
|---|---|
| Git e preservação | árvore inicialmente limpa; hashes dos bancos e materiais registrados |
| Baseline nova | 470 aprovados, 12 avisos, 1212,17 s; cobertura app 96,713%, app+ml 86,612%; concluída antes de alterar código |
| Infraestrutura | contratos, registro, executor e adaptador de leituras implementados; 183 testes incrementais aprovados |
| Avaliação | 24/24 comportamentos esperados no corpus interno sintético; coluna real pendente, sem atribuir inteligência ao simulador |
| Navegador | 74/74 desligado e 89/89 simulado; desktop/375 px, sem exceções JavaScript; relatório real separado da liberação; rodadas anteriores preservadas |
| Regressão completa | rodada final de 658 em execução, sem geração/navegador em paralelo; 470 anteriores e 188 novos; rodada intermediária interrompida preservada |
| LM Studio | Llama `llama-3.2-1b-instruct`, Q8_0, carregado pelo usuário, contexto 8192; primeiras chamadas reais executadas sequencialmente; Qwen não será carregado |
| Gate B | parcialmente demonstrado, não aprovado: alternativa JSON Schema executada, mas seleção 3/14, fundamentação 7/11 e falhas de negação/latência impedem adequação |
| Implementação permitida | infraestrutura de leitura para desenvolvimento/avaliação simulada, desligada por padrão |
| Gate C | pendente de avaliação independente e revisões; ativação real bloqueada |

Sem push, merge, download/carregamento de modelos, dados reais, ferramentas de escrita, agentes ou MCP. A Fase 05 terá somente planejamento.
