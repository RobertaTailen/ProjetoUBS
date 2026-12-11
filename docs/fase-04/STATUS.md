# STATUS — Fase 04

**APROVADO COM RESSALVAS no escopo de infraestrutura e avaliação local**, em 11/12/2026. Gate A aprovado; integração real não liberada: Gate B não atendido integralmente e Gate C pendente. Branch `feature/ai-tool-calling`; origem: `feature/ai-core-llm`, commit `930e19d`.

| Atividade | Situação |
|---|---|
| Git e preservação | árvore inicialmente limpa; 12 hashes originais preservados; main e branches anteriores inalteradas |
| Baseline nova | 470 aprovados, 12 avisos, 1212,17 s; cobertura app 96,713%, app+ml 86,612%; concluída antes de alterar código |
| Infraestrutura | contratos, registro, executor e adaptador de leituras implementados; 183 testes incrementais aprovados |
| Avaliação | simulado: 24/24 controles; Llama: seleção 3/14, fundamentação 7/11, 17/24 comportamentos conformes; interno/sintético, sem aprovação de adequação |
| Navegador | 74/74 desligado e 89/89 simulado; desktop/375 px, sem exceções JavaScript; relatório real separado da liberação; rodadas anteriores preservadas |
| Regressão completa / Gate A | 658 aprovados, 12 avisos, 1571,12 s; 470 anteriores e 188 novos; cobertura app 97,078% (2658/2738), app+ml 86,803%; sem geração/navegador em paralelo |
| LM Studio | Llama `llama-3.2-1b-instruct`, Q8_0, carregado pelo usuário, contexto 8192; validação real sequencial concluída com falhas registradas; Qwen não foi carregado pelo executor |
| Gate B | parcialmente demonstrado, não aprovado: alternativa JSON Schema executada, mas seleção 3/14, fundamentação 7/11 e falhas de negação/latência impedem adequação |
| Implementação permitida | infraestrutura de leitura para desenvolvimento/avaliação simulada, desligada por padrão |
| Gate C | pendente de avaliação independente e revisões; ativação real bloqueada |

Sem push, merge, publicação, download/carregamento de modelos pelo executor, dados reais, ferramentas de escrita, agentes ou MCP. Nenhuma dependência instalada; Python 3.13 e ambiente preservados. A Fase 05 foi somente planejada. [Relatório final](16-relatorio-final.md).
