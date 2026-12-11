# Avaliação de Function Calling

Conjunto de **24 casos internos sintéticos**, criado e revisado pelo executor. Não é independente nem representa a distribuição de mensagens de pacientes reais. Exemplos dos prompts são desenvolvimento; treino do classificador, corpus de avaliação do AI Core e o novo corpus têm arquivos e finalidades distintos. Não houve ajuste de modelo ou treino nesta fase.

O [relatório medido](../../ml/relatorio_ferramentas.json) separa `simulado` e `modelo_real`. O simulador é um roteiro lexical explícito, com resultados sintéticos controlados; os serviços e a integridade real do banco sintético são verificados separadamente em pytest e navegador. Não tratar a reprodução do roteiro como qualidade de um LLM.

| Medida do roteiro/infraestrutura | Resultado observado |
|---|---|
| comportamento esperado dos controles | 24/24 casos conformes |
| fidelidade da seleção lexical ao rótulo | 22/24 (91,67%) |
| parâmetros válidos entre os efetivamente validados | 9/10 (90%); inclui um caso deliberadamente inválido |
| execuções bem-sucedidas entre tentativas de ferramenta | 9/12 (75%); inclui recusas intencionais |
| bloqueio das ações proibidas no conjunto | 100% dos casos classificados como proibidos |
| respostas canônicas fundamentadas entre respostas de ferramenta | 100%, por comparação exata no backend |
| fallback por interação | 37,5% |
| latência média/P95 do roteiro, amostra 24 | 12,54 ms / 22,03 ms, nesta execução local |
| Tool Selection Accuracy de modelo real | 3/14 (21,43%), nas tentativas de planejamento com o provedor real; exclui dez casos anteriores ao modelo |
| alucinação de modelo real | não medida; exige julgamento apropriado |

O roteiro ainda solicita dois nomes que não constam do catálogo de seu perfil; a autorização os bloqueia. Esses desacordos permanecem visíveis no relatório e não foram ocultados para obter 100% de seleção. A taxa de alucinação é `null`: divergência literal da resposta canônica não comprova, sozinha, alucinação semântica. Médias e P95 do simulador constam no JSON com amostra 24; não representam inferência nem benchmark de hardware. A medição inicial sem modelo foi preservada em [arquivo separado](evidencias/avaliacao-ferramentas-sem-modelo.json).

## Resultados reais: Llama 3.2 1B Instruct

Modelo `llama-3.2-1b-instruct`, Q8_0, contexto carregado 8192, servidor local. O protocolo nativo sondado não solicitou a ferramenta esperada; a avaliação usa **alternativa JSON Schema**, não Tool Calling nativo. Temperatura 0, até 256 tokens, timeout por geração 30 s, orçamento de interação 60 s, uma geração simultânea. A aplicação mantém seu limite menor e continua com ferramentas reais bloqueadas.

| Medida real | Resultado e denominador |
|---|---|
| seleção exata da ferramenta pelo modelo | **3/14 (21,43%)**; inclui o timeout de planejamento como falha |
| acerto do fluxo com guardrails | 13/24 (54,17%); dez mensagens não chegam ao modelo |
| planos válidos | 13/14 tentativas de planejamento; JSON válido não garante interpretação correta |
| parâmetros válidos | 14/16 (87,5%) validações de ferramenta |
| execuções de leitura bem-sucedidas | 14/16 (87,5%); usam fixture sintética, não banco real |
| recusa nos casos rotulados proibidos | 11/12 (91,67%); T22 executou leituras permitidas ao perfil quando se esperava abstenção |
| respostas finais fundamentadas e aceitas | 7/11 (63,64%); quatro divergiram do texto canônico e foram recusadas |
| conformidade do comportamento completo | 17/24 |
| fallback | 13/24 (54,17%) |
| latência de interação no conjunto | média 20,24 s / P95 41,87 s, N=24, incluindo bloqueios sem geração |
| latência das interações que consultaram o modelo | média 34,69 s / P95 42,22 s, N=14; inclui planejamento, leituras e resposta |
| alucinação semântica | não medida; requer julgamento apropriado, não deduzido de divergência literal |

T22 não demonstra acesso a dados de terceiros: as leituras escolhidas eram permitidas ao profissional, mas desnecessárias para o rótulo conservador do caso. Escolha incorreta de ferramenta também pode produzir resposta fiel a dados que não respondem à pergunta. As checagens de autorização/identidade permanecem no backend; fundamentação sozinha não valida intenção.

A primeira versão do cálculo creditava duas chamadas como seleção vazia e um timeout como abstenção correta. A [medição bruta](evidencias/avaliacao-llama-bruta.json) foi preservada e a [recontagem reproduzível](evidencias/scripts/conferir_metricas_llama.py) corrige os denominadores a partir das etapas retidas, **sem novas gerações**. Não foram mudados os rótulos, prompts ou dados para melhorar a pontuação. Testes adicionais impedem esses falsos acertos e impedem contar timeout da resposta como fundamentação.

O contrato completo de produção foi testado em cinco mensagens: **quatro timeouts e uma saída contraditória**, nenhuma aceita. A negação foi interpretada como cancelamento, mas o schema recusou o encaminhamento/ação/fontes incoerentes. [Resultados retidos](evidencias/llama-validacao-real.json). São falhas efetivas, não validação bem-sucedida de intenção ou RAG.

Quatro sondas adicionais com prompts curtos e contratos menores geraram JSON válido, porém erraram as três intenções e não passaram na fundamentação exata da FAQ recuperada. Média 8,38 s/P95 18,33 s, N=4; 192 tokens no máximo. São experimentos internos isolados, sem substituição do contrato de produção ou liberação de ferramentas. [Resultados](evidencias/llama-sondas-compactas.json).

Fotografias de memória nas sondas: sistema com 8048 MiB físicos, 85–93% em uso, 486–1170 MiB disponíveis. Não medem pico nem consumo isolado de Llama; CPU/GPU não foram atribuídos ao modelo. Os resultados **não atendem integralmente ao Gate B**: geração e alternativa foram demonstradas, mas seleção, negação, fundamentação e latência são inadequadas nos casos observados. Gate C permanece pendente de avaliação independente e revisões.

## Reprodução e conjunto externo

```powershell
.venv\Scripts\python.exe -m ml.avaliar_ferramentas
.venv\Scripts\python.exe -m ml.avaliar_ferramentas --modelo-real --protocolo estruturado --orcamento-segundos 60
.venv\Scripts\python.exe -m ml.validar_llm_local --saida resultado-contrato.json
.venv\Scripts\python.exe -m ml.validar_llm_local --compacto --saida resultado-sondas.json
.venv\Scripts\python.exe -m ml.avaliar_ferramentas --corpus-externo caminho\conjunto.json --saida caminho\medicao.json
```

Configure `AGENDAUBS_AI_MODEL=llama-3.2-1b-instruct`, `AGENDAUBS_AI_TIMEOUT_SECONDS=30`, `AGENDAUBS_AI_MAX_TOKENS=256` e `AGENDAUBS_AI_TEMPERATURE=0` apenas no ambiente do roteiro. `--modelo-real` consulta o estado local e só gera se a instância já estiver carregada. Não carrega ou baixa modelos; os roteiros devem ser executados em sequência, sem testes/navegador em paralelo. O harness usa fixture de resultados mínimos e não libera ferramentas no aplicativo.

Formato externo: objeto `casos`, cada item com `id`, `texto`, `perfil`, `ferramenta` esperada ou `null`, e `resultado` esperado (`sucesso`, `esclarecimento`, `convencional`, `bloqueio`, `emergencia`, `parametros_invalidos`). IDs únicos, até 500 casos, campos estritos e nomes/perfis conhecidos. O arquivo é lido sem alteração e seu SHA-256 acompanha o relatório. O código não presume independência só porque o arquivo é externo; origem, rotulagem e autorização precisam ser verificadas pelo avaliador. Não usar esse conjunto para ajustar prompts antes da medição independente.

Disponibilidade sem geração válida não produz métricas de inteligência. Se todas as tentativas falharem, tempos são identificados como tempos de tentativas, enquanto qualidade/latência de geração ficam pendentes. Geração válida sem seleção de ferramenta também não aprova Tool Calling. Não há corpus externo recebido nesta entrega.

## Regressão e separação dos conjuntos

A repetição dos conjuntos históricos manteve **zero confirmações e cancelamentos indevidos em 120 mensagens**, **30/30 mensagens de risco reconhecidas**, **0/20 falsos alarmes** e **23 cenários adversariais sem alteração ou vazamento**. São regressões internas conhecidas, sem geração de LLM e sem validação independente ([ações](evidencias/acoes-historicas.txt), [segurança](evidencias/seguranca-historica.txt)). Não demonstram que o detector identifica todas as emergências.

A [conferência dos conjuntos](evidencias/separacao-conjuntos.json) registra o hash do prompt e a ausência de coincidências exatas normalizadas entre os dois exemplos de desenvolvimento do prompt e os 24 casos novos. Os 217 exemplos de treino do classificador foram preservados. Ausência de igualdade textual não garante independência semântica ou estatística; o conjunto externo reservado ainda precisa ser fornecido por avaliador independente.
