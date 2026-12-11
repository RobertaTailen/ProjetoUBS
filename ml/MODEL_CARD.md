# Model card — classificador de intenção (intencao-v2)

## O que faz

Lê a resposta livre do paciente ao lembrete de consulta, por WhatsApp ou SMS, e diz se ele quer **confirmar**, **cancelar**, **remarcar** ou **outro** (dúvida, saudação, engano). A IA só age sozinha quando tem confiança alta. Os demais casos viram tarefa para a recepção.

| Intenção | Ação automática quando a confiança é alta | Senão |
| --- | --- | --- |
| confirmar (≥ 0,70) | confirma a consulta e responde ao paciente | tarefa "responder" |
| cancelar (≥ 0,80) | envia um link para o paciente confirmar o cancelamento; a consulta continua ativa até essa confirmação | tarefa "responder" |
| remarcar (≥ 0,50) | abre tarefa "remarcar" para a recepção | tarefa "responder" |
| outro | abre tarefa "responder" | — |

O limiar de cancelar é mais alto porque uma intenção errada pode confundir o paciente e a recepção; a consulta só é cancelada depois da confirmação explícita do paciente.

## Modelo

- TF-IDF de n-gramas de caracteres (2 a 5), sem acentos e em minúsculas. Isso tolera erros de digitação ("vo sim", "nao", "siim").
- Regressão logística (C = 10, classes balanceadas). É pequena, rápida e fácil de inspecionar.
- Treinada ao iniciar a aplicação, a partir de `ml/intencoes.csv`.

## Dados

São 217 mensagens curtas sintéticas: 61 de confirmar, 52 de cancelar, 46 de remarcar e 58 de outro. Não há dado de paciente real. A versão 2 inclui perguntas sobre data e horário como exemplos negativos de remarcação, além de variações coloquiais. Respostas ambíguas, como "talvez" e "acho que sim", continuam na classe **outro**, para irem a uma pessoa.

## Avaliação

Validação cruzada estratificada com 5 partes, repetida 10 vezes (2.170 previsões, cada uma feita por um modelo que não viu aquele exemplo). Reproduza com `python -m ml.avaliar`.

| Métrica | Valor |
| --- | --- |
| Acurácia geral | 85,3% |
| F1 macro | 0,855 |
| Precisão das intenções que dispensam tarefa da recepção | 97,6% |
| Intenções de cancelamento incorretas | 2,8 por mil mensagens |
| Intenções de confirmação incorretas | 5,5 por mil mensagens |
| Confirmações sem tarefa da recepção | 73,8% |
| Cancelamentos encaminhados para confirmação do paciente sem tarefa | 51,5% |

## Guarda de segurança (`app/ia/guarda.py`, guarda-v2)

A tabela acima descreve o que o modelo **sugere**. Quem autoriza é a guarda determinística, que só restringe:

- confirma apenas se o modelo sugerir confirmar com confiança ≥ 0,70 **e** a mensagem inteira for reconhecida como afirmativa;
- negação, dúvida, condição, pergunta, contradição ou palavra e símbolo desconhecidos mantêm a consulta e vão para a recepção;
- um "sim" solto não confirma se houver pedido de cancelamento ou tarefa de resposta ou remarcação em aberto;
- pedido de cancelamento só envia o link; a consulta nunca é cancelada por mensagem.

Avaliação das ações em 120 mensagens sintéticas separadas do treino (`python -m ml.avaliar_acoes`):

| Métrica | Sem guarda | Com guarda |
| --- | --- | --- |
| Confirmações indevidas | 8 de 31 | 0 de 15 |
| Pedidos de cancelamento indevidos | 6 de 17 | 1 de 21 |
| Precisão das ações automáticas | 70,8% | 97,2% |
| Mensagens de confirmação atendidas sem pessoa | 65,7% | 42,9% |
| Mensagens encaminhadas a uma pessoa | 60,0% | 70,0% |

O modelo não mudou: nesse conjunto, acurácia de 67,5% e F1 macro de 0,690, bem abaixo da validação cruzada. O conjunto foi escrito pelo mesmo autor da guarda, antes dela; não é validação independente de terceiros nem com pacientes reais.

A tabela é a medição da guarda-v1. A revisão técnica encontrou pedidos de **não** cancelar que recebiam o link ("não cancelem minha consulta", "cancela não") e gerou a guarda-v2. Na guarda-v2 o mesmo conjunto dá 0 de 20 pedidos de cancelamento indevidos, 100% de precisão das ações e 70,8% de encaminhamento. Como a correção foi feita depois de conhecer os resultados, esses números são de **regressão**, não de avaliação independente.

Emergência e cenários adversariais: `python -m ml.avaliar_seguranca`. Na Fase 02, o detector não reconheceu 3 de 30 mensagens de risco. A Fase 03 ampliou as expressões e as regressões; [resultados e limites](../docs/fase-03/12-avaliacao-ia.md). Ele não substitui atendimento nem triagem.

## Limites e cuidados

- Com 217 exemplos sintéticos, as métricas são uma **estimativa inicial**, não uma validação com pacientes reais. Antes de usar o modelo em uma UBS, obtenha aprovação, rotule mensagens anonimizadas de forma segura e reavalie.
- O modelo não usa nenhum dado pessoal além do texto da mensagem. Idade, sexo, raça, renda e endereço não entram (RNF-IA-03).
- Toda decisão fica na auditoria com a versão do modelo (`ia:intencao-v2`), a versão da guarda, o motivo e se a sugestão foi bloqueada, sem o texto do paciente. Desde a Fase 03 a confirmação explica como corrigir engano, remarcar ou cancelar (RNF-IA-02).
- Ironia, áudio, figurinhas e mensagens longas com vários assuntos vão para a recepção, como "outro" ou com confiança baixa.
- Este classificador não usa um serviço externo nem envia mensagens a um LLM. O AI Core opcional do assistente administrativo utiliza adaptador local separado, sem participar da autorização de escrita do webhook. Sua avaliação está em `AVALIACAO_AI_CORE.md`; geração real permanece pendente enquanto não houver modelo carregado.
