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
| latência média/P95 do roteiro, amostra 24 | 4,91 ms / 8,34 ms, nesta execução local |
| Tool Selection Accuracy de modelo real | não medida |
| alucinação de modelo real | não medida; exige julgamento apropriado |

O roteiro ainda solicita dois nomes que não constam do catálogo de seu perfil; a autorização os bloqueia. Esses desacordos permanecem visíveis no relatório e não foram ocultados para obter 100% de seleção. A taxa de alucinação é `null`: divergência literal da resposta canônica não comprova, sozinha, alucinação semântica. Médias e P95 do simulador constam no JSON com amostra 24; não representam inferência nem benchmark de hardware.

Avaliar futuramente com modelo real: seleção correta/incorreta, omissões/chamadas desnecessárias, argumentos, negações, ambiguidades, autorização, fontes, integridade, falhas de backend/modelo, timeout e latência. Testes de infraestrutura injetam falhas, múltiplas chamadas, saída alucinada e documentos maliciosos de forma explícita; não atribuem esse resultado ao modelo.

## Reprodução e conjunto externo

```powershell
.venv\Scripts\python.exe -m ml.avaliar_ferramentas
.venv\Scripts\python.exe -m ml.avaliar_ferramentas --modelo-real --protocolo nativo
.venv\Scripts\python.exe -m ml.avaliar_ferramentas --corpus-externo caminho\conjunto.json --saida caminho\medicao.json
```

`--modelo-real` consulta o estado local; só gera se uma instância conversacional já estiver carregada. Não carrega ou baixa modelos. Na execução desta fase o Qwen permaneceu descarregado e a coluna real ficou pendente, com amostra zero e métricas `null`. O harness de avaliação usa fixture de resultados mínimos e não libera ferramentas no aplicativo.

Formato externo: objeto `casos`, cada item com `id`, `texto`, `perfil`, `ferramenta` esperada ou `null`, e `resultado` esperado (`sucesso`, `esclarecimento`, `convencional`, `bloqueio`, `emergencia`, `parametros_invalidos`). IDs únicos, até 500 casos, campos estritos e nomes/perfis conhecidos. O arquivo é lido sem alteração e seu SHA-256 acompanha o relatório. O código não presume independência só porque o arquivo é externo; origem, rotulagem e autorização precisam ser verificadas pelo avaliador. Não usar esse conjunto para ajustar prompts antes da medição independente.

Disponibilidade sem geração válida não produz métricas de inteligência. Se todas as tentativas falharem, tempos são identificados como tempos de tentativas, enquanto qualidade/latência de geração ficam pendentes. Geração válida sem seleção de ferramenta também não aprova Tool Calling. Não há corpus externo recebido nesta entrega.
