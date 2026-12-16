# Avaliação de interoperabilidade

Avaliação interna sintética pelo próprio executor. Mesmo banco/relógio operacional, mesmas entradas e contratos: executor direto versus chamada MCP efetiva via pipes e subprocesso. Compara saída estruturada tipada e texto JSON equivalente, não apenas presença de resposta.

A primeira rodada confirmou sete equivalências, quatro recusas, descoberta filtrada nos três perfis e quatro subprocessos encerrados; protocolo negociado 2026-07-28, SDK 2.3.0. Bruto e tempos iniciais preservados em evidencias/interoperabilidade-primeira.json. A medição final será identificada separadamente após as correções.

Os tempos diretos excluem auditoria MCP e não têm custo de pipes, sessão ou framing. A diferença observada inclui esses controles e aquecimento; ordem direto→MCP e N pequeno não isolam custo causal do protocolo. Reportar sucessos e recusas separadamente, e o total com denominador explícito. P95 de amostra pequena aproxima o máximo; não demonstra escala.

Leituras pessoais são validadas sem armazenar seus resultados no relatório; equivalência é comparada em memória. Fotografia das tabelas, excluindo auditoria, comprova ausência de mutação administrativa nos ensaios. A auditoria é a escrita técnica autorizada, não ferramenta administrativa.

Protocolo/SDK testados não significam conformidade integral ou certificação oficial. Cliente externo de terceiro, Linux/Docker/CI e ambientes de produção não foram verificados. Nenhum resultado mede capacidade generativa do Llama. Gate C permanece pendente; mecanismo externo de avaliação anterior e código congelado não foram alterados.

## Medição final

Código da aplicação: `b06cfe4`; coleta em 15/12/2026 às 16:24, [bruto](evidencias/interoperabilidade-final.json) e [agregação](evidencias/interoperabilidade-resumo.json). Quatro conexões e quatro encerramentos confirmados, 11 chamadas: sete autorizadas, quatro bloqueadas, nenhuma falha inesperada e um erro de validação provocado. Sete saídas equivalentes ao executor direto, sete schemas aceitos, três perfis e zero gerações. As quatro recusas foram permissão gerencial, escrita, parâmetro de identidade e ferramenta inexistente. Auditoria foi acrescentada; as tabelas administrativas da fixture permaneceram iguais.

| Escopo | N | Média | P95 |
|---|---:|---:|---:|
| Todas as chamadas MCP, incluindo quatro recusas | 11 | 57,69 ms | 171,03 ms |
| Leituras MCP bem-sucedidas | 7 | 65,10 ms | 171,03 ms |
| Recusas MCP esperadas | 4 | 44,74 ms | 51,00 ms |
| Mesmas leituras pelo executor direto | 7 | 14,81 ms | 74,29 ms |
| Diferença observada por par | 7 | 50,29 ms | 96,75 ms |

Inicialização/descoberta/encerramento ficam fora desses tempos. As fotografias RSS dos três processos autorizados foram 174.829.568, 174.891.008 e 174.972.928 bytes (aproximadamente 166,7–166,9 MiB); não são pico, consumo isolado do SDK ou medição do Llama. Processos não permanecem ativos após os contextos do cliente. O ensaio demonstra reutilização e interoperabilidade local, com custo adicional de transporte/validação/auditoria; não demonstra ganho de qualidade de inteligência.

