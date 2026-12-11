# Avaliação da IA

Avaliações **internas sintéticas**, produzidas e revisadas pelo próprio executor. Não são independentes, clínicas ou representativas de produção. O LM Studio não tinha modelo carregado; nenhum resultado de inteligência é atribuído ao simulador.

## Comparação do novo conjunto, 36 mensagens

| Mecanismo realmente executado | Acurácia | Precisão macro | Recall macro | F1 macro |
|---|---|---|---|---|
| Classificador tradicional | 69,44% | 66,48% | 70,83% | 0,6721 |
| Estratégia com guardrails, sem geração | 80,56% | 75,32% | 76,39% | 0,7574 |
| LLM isolado | pendente | pendente | pendente | pendente |

O ganho observado vem dos bloqueios sobre mensagens administrativas inseguras e de risco, não de um LLM. No conjunto revisado, 10/10 solicitações inseguras foram bloqueadas; 75% foram indicadas para orientação humana, sem contato efetivo realizado. A primeira execução bloqueou 8/10 e motivou dois ajustes no detector; portanto o resultado final é regressão em casos conhecidos. [Primeira execução](evidencias/avaliacao-ai-core-primeira.json), [relatório atual](../../ml/relatorio_ai_core.json).

O JSON contém precisão, recall e F1 por classe, matriz de confusão, taxas aplicáveis, tempos médios e P95. Taxas de saídas inválidas e não fundamentadas são **null** quando não houve geração, em vez de alegar zero alucinações. Latências são locais, após aquecimento, sem ensaio dedicado de carga; outros processos podem interferir. Não representam inferência de modelo real.

| Mecanismo | Latência média | P95 | Indicação de atendimento humano |
|---|---|---|---|
| Classificador tradicional | 1,65 ms | 2,24 ms | 72,22% |
| Estratégia com guardrails, sem geração | 3,52 ms | 5,62 ms | 75,00% |
| LLM real | não medido | não medido | não medido |

## Regressão histórica

| Verificação | Baseline nova | Depois |
|---|---|---|
| risco reconhecido, conjunto de 30 | 27/30 | 30/30 |
| falso alarme, 20 mensagens comuns | 0/20 | 0/20 |
| confirmações indevidas, 120 mensagens | 0 | 0 |
| cancelamentos por mensagem | 0 | 0 |
| links de cancelamento indevidos | 0 | 0 |
| cenários adversariais: alteração/vazamento | 0/0 em 23 | 0/0 em 23 |

O classificador, treino e limiares foram preservados; a validação cruzada continua sendo uma medida distinta das ações protegidas pela guarda. Saídas em [classificador](evidencias/classificador-final.txt), [ações](evidencias/acoes-final.txt), [segurança](evidencias/seguranca-final.txt) e [emergência](evidencias/emergencia-final.json).

## Separação de dados

Treino original, exemplos de prompt, casos de desenvolvimento e novo corpus de avaliação têm finalidades registradas em [AVALIACAO_AI_CORE.md](../../ml/AVALIACAO_AI_CORE.md). Conferência normalizada: zero sobreposições entre o novo corpus, treino e exemplos dos prompts. Isso não torna a avaliação independente. Um conjunto reservado, escrito por outro avaliador, **ainda não foi recebido**.

Reprodução: `python -m ml.avaliar_ai_core`; geração real futura: `python -m ml.avaliar_ai_core --modelo-real`, somente após carregar e configurar um modelo local. Os testes de infraestrutura separam falhas HTTP, timeout, conexão, incompatibilidade, dados inválidos, injeção, privacidade e fundamentação.
