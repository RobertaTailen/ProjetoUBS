# Validação real do LLM

Inspeção de 11/12/2026: servidor local em `127.0.0.1:1234` respondeu às três listagens. [Resposta obtida](evidencias/lmstudio-inicial.json).

| Modelo instalado | Estado observado | Característica declarada pelo servidor |
|---|---|---|
| `qwen/qwen3-vl-4b` | descarregado, nenhuma instância | Q4_K_M; contexto máximo 262144; treinado para ferramentas |
| `llama-3.2-1b-instruct` | descarregado, nenhuma instância | Q8_0; contexto máximo 131072; não declarado como treinado para ferramentas |
| `text-embedding-nomic-embed-text-v1.5` | descarregado | embeddings; não é modelo conversacional |

Essas propriedades são declarações da listagem, não capacidades demonstradas em inferência. O contexto máximo do arquivo não é uma janela efetivamente carregada nem um orçamento medido. A versão exata do aplicativo não foi obtida por essas respostas; a compatibilidade é descrita pelos endpoints observados.

**Gate B bloqueado. Nenhum modelo generativo utilizado; nenhuma chamada real de geração executada.** Não há latências, tokens, consumo de inferência, taxas de saídas válidas ou resultados de português atribuíveis a um modelo real. Listar arquivos baixados em `/v1/models` não comprova carregamento.

O pedido permite, nessa situação, somente infraestrutura desligada por padrão e testes simulados. Não carregar modelos automaticamente, não usar o modelo de embeddings para conversar e não ativar ferramentas reais. Priorizar Qwen quando o responsável disponibilizar uma instância; avaliar Llama separadamente, sem presumir equivalência.

## Roteiro pendente

Em banco sintético separado, com instância previamente carregada: pergunta administrativa, intenção, negação, ambiguidade, JSON Schema, conhecimento com fonte, fora de escopo, manipulação e fallback. Depois, seleção das sete ferramentas conforme perfil, parâmetros, resultados vazios, erro de backend, chamadas proibidas e resposta fundamentada. Registrar modelo/quantização, janela carregada, limite de tokens, configuração, todas as tentativas válidas/inválidas, média, P95 e tamanho da amostra, uso de tokens e recursos efetivamente mensuráveis.

O adaptador de transporte pode ser verificado com HTTP local simulado. Isso testa contrato e falhas, não inteligência ou suporte nativo do Qwen. A [documentação de ferramentas do LM Studio](https://lmstudio.ai/docs/developer/openai-compat/tools) descreve solicitações em `tools` e devolução de `tool_calls`; a [listagem nativa](https://lmstudio.ai/docs/developer/rest/list) distingue arquivos e instâncias carregadas. A validação nesta máquina continua pendente.
