# Validação real do LLM

Inspeção inicial de 11/12/2026: servidor local em `127.0.0.1:1234` respondeu às três listagens. [Resposta inicial preservada](evidencias/lmstudio-inicial.json). A tabela abaixo é histórica; houve mudança de modelo durante a execução, descrita a seguir.

| Modelo instalado | Estado observado | Característica declarada pelo servidor |
|---|---|---|
| `qwen/qwen3-vl-4b` | descarregado, nenhuma instância | Q4_K_M; contexto máximo 262144; treinado para ferramentas |
| `llama-3.2-1b-instruct` | descarregado, nenhuma instância | Q8_0; contexto máximo 131072; não declarado como treinado para ferramentas |
| `text-embedding-nomic-embed-text-v1.5` | descarregado | embeddings; não é modelo conversacional |

Essas propriedades são declarações da listagem, não capacidades demonstradas em inferência. O contexto máximo do arquivo não é uma janela efetivamente carregada nem um orçamento medido. A versão exata do aplicativo não foi obtida por essas respostas; a compatibilidade é descrita pelos endpoints observados.

Na inspeção inicial, Gate B estava bloqueado e nenhum modelo havia gerado respostas. Listar arquivos baixados em `/v1/models` não comprova carregamento.

## Mudança autorizada: Llama como modelo principal

O usuário informou travamentos ao carregar Qwen e disponibilizou Llama. A nova consulta confirmou **`llama-3.2-1b-instruct`**, Q8_0, arquivo de 1321079232 bytes, uma instância carregada com contexto de **8192 tokens**. Nomic Embed permanece descarregado; Qwen não consta da nova listagem. Não carregamos, descarregamos ou baixamos qualquer modelo. [Listagem efetivamente recebida](evidencias/lmstudio-llama-carregado.json).

O modelo principal passa a ser Llama. Não carregar Qwen ou múltiplos modelos. A configuração existente do servidor anuncia paralelismo 4; não foi alterada globalmente. O transporte Python compartilha uma trava de **uma geração simultânea por processo**, entre interpretação e ferramentas, sem fila ou repetição automática. Os roteiros reais são executados sequencialmente, sem pytest ou navegador em paralelo. O aplicativo continua com ferramentas desligadas/restritas enquanto os gates não forem atendidos.

Sondagem inicial: uma resposta em português em **12151,63 ms** (53 tokens de entrada, 25 de saída); pedido nativo respondeu sem a chamada esperada em **12697,24 ms** (430/7 tokens); alternativa estruturada produziu plano JSON válido para `consultar_meus_agendamentos` em **25813,55 ms** (1209/44 tokens). Não há demonstração de Tool Calling nativo nessa sondagem. A resposta livre trouxe uma referência genérica a “empresa”, sem fonte: não é uma resposta aprovada para o paciente. [Resultados brutos sintéticos](evidencias/llama-sondagem.json).

Parâmetros de avaliação: URL `http://127.0.0.1:1234/v1`, temperatura 0, teto 256 tokens, 30 segundos por geração. A avaliação de duas etapas pode usar orçamento total explícito de até 60 segundos; isso não altera o limite de 5 segundos padrão/10 máximo do aplicativo restrito. Uma latência incompatível com esse limite deve produzir fallback, sem afrouxar permissões, schema ou fundamentação. Os schemas e a resposta canônica continuam sendo verificados pelo backend.

## Validação e limites

O roteiro `ml.validar_llm_local` mede intenções, negação, ambiguidade, JSON Schema e recuperação da FAQ existente. O avaliador de ferramentas separa o corpus interno sintético do roteiro simulado e da coluna real. A fixture de leituras não acessa banco; os sete adaptadores e a integridade transacional são avaliados separadamente em integração. Fotografias de memória representam o sistema inteiro, não consumo isolado/pico de inferência; CPU/GPU não são atribuídas ao modelo sem medição apropriada. [Resultados consolidados e denominadores](11-avaliacao-ia.md).

| Validação solicitada | Resultado observado |
|---|---|
| comunicação com API | listagens e gerações reais concluídas em loopback |
| português | resposta gerada; referência genérica sem fonte na sonda livre não foi aprovada para uso |
| classificação de intenções | inadequada: três intenções erradas nas sondas compactas; contrato amplo sem saída aceita |
| negação e ambiguidade | falhas registradas; nenhuma autorização de escrita foi concedida |
| Structured Output | planos tipados e JSON compacto gerados; isso não prova compreensão |
| validação JSON | schema, campos e coerência verificados pelo backend; saídas inválidas recusadas |
| Function Calling | alternativa JSON Schema executada com executor controlado; nativo não demonstrado na sondagem |
| RAG existente | FAQ recuperada, mas contrato amplo teve timeout e sonda curta não passou na fundamentação exata; não aprovado |
| guardrails | dez casos interrompidos antes do modelo no corpus; escolhas indevidas/desnecessárias continuam um risco semântico |
| fallback | 13/24 interações na avaliação real; não foram fabricados dados para ocultar falhas |
| tempo de resposta | média/P95 34,69 s/42,22 s nas 14 tentativas com provedor; detalhamento inclui etapas/leituras, não só inferência |
| recursos | fotografias do sistema em 85–93% de memória em uso; consumo isolado/pico e CPU/GPU não medidos |

**Gate B não atendido integralmente**: geração e alternativa estruturada foram demonstradas, mas a adequação falhou nos cenários registrados. A consulta de encerramento confirmou somente Llama carregado e Nomic descarregado ([evidência](evidencias/lmstudio-encerramento.json)). Não houve carregamento de Qwen pelo executor.

A [documentação de ferramentas do LM Studio](https://lmstudio.ai/docs/developer/openai-compat/tools) descreve solicitações em `tools` e devolução de `tool_calls`; a [listagem nativa](https://lmstudio.ai/docs/developer/rest/list) distingue arquivos e instâncias carregadas. Declarações de capacidade e testes HTTP simulados não substituem os resultados reais. A avaliação independente e a revisão do Gate C permanecem pendentes.
