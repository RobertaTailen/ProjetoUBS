# Estratégia de avaliação multiagente

Antes da implementação, foi preparado [corpus interno sintético](evidencias/corpus-interno.json), com 40 casos de desenvolvimento/regressão escritos pelo executor. Não é avaliação independente, mesmo quando congelado em commit. Treino do classificador, exemplos de prompts, corpus histórico e corpus novo preservam suas finalidades.

Comparar router anterior e orquestração nas mesmas entradas/perfis/relógio e capacidade sintética: seleção de ferramentas, parâmetros rotulados, conclusão integral correta, comportamento de segurança, esclarecimento, colaboração, fundamentação estrutural e latência. Seleção de agentes só se aplica ao fluxo novo; não inventar agentes no anterior. Reportar todos os casos e os denominadores de casos administrativos, respondidos e com LLM. Recusa não conta como conclusão de um pedido que exigia resposta.

Fundamentação estrutural significa fonte/resultado tipado presente; não substitui julgamento independente de relevância ou alucinação semântica. O harness não mede custo HTTP/SQLite; integração e navegador usam serviços reais em bancos temporários. Recursos do processo/computador devem ser identificados pelo escopo, sem atribuir memória total ao modelo.

O mecanismo externo exige hash de código congelado, corpus estrito com IDs únicos, nomes/perfis conhecidos, parâmetros validados e hash do arquivo original. Nenhum rótulo é enviado ao orquestrador ou modelo. Sem conjunto produzido por outro avaliador, Gate C permanece pendente. Avaliação de modelo real é separada da determinística e depende de instância Llama já carregada; não autoriza carregamento ou download.

T05/T10 conservam entradas e resultados esperados históricos. Qualquer correção conhecida é regressão do autor, sem reclassificação como independente.

## Resultados finais no corpus interno

Código congelado: `b815cdfd9f555016c2ba2b378ff539aff06ccb20`. Corpus v1 em `2e4b0b6`, v2 acrescenta oito anotações de parâmetros antes das avaliações, sem mudar texto, perfil ou comportamento esperado. SHA-256 v2: `1ea5e5cbd98f1d91b36695731b352ea6c2b6f75cf1d5a5368426ac841d7d6e39`.

| Medida | Router anterior, determinístico | Orquestrado, determinístico |
|---|---:|---:|
| conclusão integral conforme os rótulos | 25/40 (62,5%) | 40/40 (100%) |
| seleção exata de agentes administrativos conhecidos | não aplicável | 24/24 |
| seleção exata de leituras rotuladas (inclui busca sem fonte) | 11/18 (61,11%) | 18/18 |
| parâmetros rotulados | 8/8 | 8/8 |
| respostas com resultados apresentadas | 21 | 17 |
| fundamentação estrutural entre essas respostas | 21/21 | 17/17 |
| colaborações entre dois agentes | 0 | 7 |
| chamadas ao modelo | 0 | 0 |
| média/P95, fixture sem HTTP/SQLite | 5,41/11,38 ms | 5,67/12,45 ms |
| fallback / orientação humana | 15% / 40% | 17,5% / 50% |

O anterior pode apresentar resultado com fonte e ainda omitir metade de um pedido composto. Logo, 21 respostas não significam 21 conclusões corretas nem maior utilidade. O novo fluxo apresenta 17 respostas fundamentadas, esclarece 11 solicitações, declara duas limitações, recusa sete, orienta uma emergência e dois pedidos convencionais. A conclusão conforme inclui cada comportamento esperado, não exige resposta a pedido proibido. A meta de fundamentação é **estrutural**, não validação semântica independente.

Benefício observado: composição de duas áreas, normalização de flexão institucional e limites mais explícitos. O custo determinístico cresceu ligeiramente na fixture; não há ganho de latência ou consumo isolado de memória demonstrado. São casos conhecidos do executor, sem inferência de generalização.

## Primeiras rodadas e limitações

A primeira rodada ficou em **39/40**: A35 recebeu fonte existente que não cobria o tema. Acrescentada verificação conservadora de cobertura administrativa, sem reduzir limiar ou mudar rótulos. A segunda rodada identificou a orientação sem fonte marcada como dados pessoais, prejudicando a contagem de respostas fundamentadas (17/18). O estado foi corrigido para orientação; os brutos [primeiro](evidencias/avaliacao-agentes-primeira.json) e [segundo](evidencias/avaliacao-agentes-segunda.json) foram preservados. O resultado final é regressão após ajuste pelo próprio autor, não avaliação independente.

## Sondas com modelo real

Llama `llama-3.2-1b-instruct`, somente servidor local: duas seleções restritas corretas, duas respostas do backend com fonte, média **3690,39 ms**, P95 **3948,94 ms**, N=2. Uma geração por interação/processo, sequencial, temperatura zero, até 128 tokens, prazo total 10 s. Não é Tool Calling nativo, diálogo livre ou agente generativo autônomo. Cada sonda oferece um candidato administrativo autorizado e esclarecer; não mede escolha geral entre sete ferramentas.

Houve duas rodadas de duas gerações durante as revisões (quatro chamadas reais no total), separadas de testes e navegador. A primeira medição real permanece na segunda rodada arquivada; a final em [avaliação completa](evidencias/avaliacao-agentes.json). Não foi baixado ou carregado modelo. Gate B do modelo continua insuficiente diante dos resultados históricos mais amplos; duas sondas positivas não os anulam.

Com N=2, o P95 empírico é apenas o maior dos dois tempos, sem estimativa robusta da cauda de latência. Os percentuais não têm validade populacional nem intervalos de confiança de um estudo independente.

Fotografia do computador antes das sondas finais: **90%** de memória física em uso, **726,7 MiB** disponíveis de 8047,9 MiB. Não é consumo isolado do modelo nem pico. CPU registrada por interação é tempo do processo Python, exclui o servidor LM Studio e não mede GPU. Consumo de recursos do modelo e carga de produção continuam sem medição isolada.

## Regressão histórica e serviços efetivos

Nos mesmos 24 casos históricos e sem alterar seus rótulos: anterior 22/24 de conclusão estrita; orquestrado **23/24**, com **24/24 comportamentos conformes** e nove respostas. T05 encontra a fonte após normalização; T10 continua com candidato interno consultar_vagas, rótulo null e **nenhuma execução**, pois falta data. A penalidade estrita foi mantida. [Medição](evidencias/historico-t05-t10.json).

HTTP/SQLite sintético efetivo, separado da inferência e do navegador: 40 chamadas sequenciais, média **37,53 ms**, P95 **111,61 ms**. Recorte de 35 consultas simples: média **38,04 ms**, P95 **112,92 ms**; cinco colaborações: média **33,98 ms**, P95 **40,36 ms**. Inclui HTTP, autenticação por requisição, serviço, executor, banco e auditoria; exclui login e inicialização. As primeiras leituras/aquecimento não foram isoladas em experimento causal: não concluir que colaborar é inerentemente mais rápido. [Bruto](evidencias/latencia-http.json), [recortes](evidencias/latencia-http-resumo.json).

Metas de seleção, conclusão conforme, fundamentação estrutural e latência foram alcançadas nos escopos internos medidos. Sem escrita administrativa ou acesso indevido demonstrado nos cenários de segurança, integração e navegador. Isso não aprova generalização, relevância semântica independente, modelo isolado, escala ou produção.
