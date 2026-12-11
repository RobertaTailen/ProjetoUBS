# Saída estruturada

`InterpretacaoLLM` em `app/ia/contratos.py` usa Pydantic estrito e `extra="forbid"`. Todos os campos são obrigatórios; dados opcionais no sentido de negócio usam `null` ou lista vazia explicitamente.

| Campo | Restrição |
|---|---|
| `intent` | confirmar, cancelar, remarcar, agendar, informacao, humano, outro |
| `requires_clarification`, `requires_human` | booleanos reais, sem coerção de strings |
| `requested_date` | data ISO válida, literal da mensagem; sem resolver datas relativas |
| `preferred_period` | manha, tarde ou null; apenas para agendar/remarcar |
| `suggested_action` | consultas, agendar, espera, esclarecer, recepcao, informar |
| `response` | 1–1000 caracteres, depois confrontada com texto permitido |
| `source_ids` | até cinco identificadores, validados contra o contexto recebido |

O parser recusa JSON inválido, incompleto, cercado de Markdown, com chaves repetidas, tipos incorretos, campos extras e saída acima de 8.000 caracteres. A validação semântica confronta intenção, ação, esclarecimento, encaminhamento e fontes. Data inventada e texto fora das respostas permitidas são descartados.

Nenhum campo autoriza escrita. O sistema não usa confiança declarada pelo LLM como probabilidade; esse campo nem existe no contrato. O classificador tradicional mantém as probabilidades e limiares anteriores.

A API do assistente tem contrato próprio `RespostaAssistente`, sem saída bruta, data solicitada ou detalhes técnicos. O painel também usa esquemas de resposta. O restante dos contratos legados permanece sujeito ao risco AU-18 de esquemas incompletos; não se declara essa pendência totalmente resolvida.
