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

## Limites e cuidados

- Com 217 exemplos sintéticos, as métricas são uma **estimativa inicial**, não uma validação com pacientes reais. Antes de usar o modelo em uma UBS, obtenha aprovação, rotule mensagens anonimizadas de forma segura e reavalie.
- O modelo não usa nenhum dado pessoal além do texto da mensagem. Idade, sexo, raça, renda e endereço não entram (RNF-IA-03).
- Toda decisão automática fica na auditoria com a versão do modelo (`ia:intencao-v2`), e toda resposta automática diz como desfazer ("se foi engano, ligue para a UBS").
- Ironia, áudio, figurinhas e mensagens longas com vários assuntos vão para a recepção, como "outro" ou com confiança baixa.
- O modelo não usa um serviço externo nem envia mensagens a um LLM. Uma evolução futura pode avaliar modelos sem alterar os limites de segurança, a auditoria ou o encaminhamento para a equipe humana.
