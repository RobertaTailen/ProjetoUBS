# Assistente inteligente

Reaproveitados o assistente, os agentes e as ferramentas existentes; **nenhum agente novo, nenhuma escrita autônoma, nenhuma geração real liberada, MCP inalterado**.

| Mudança | Onde | Chamada ao modelo? |
|---|---|---|
| Sugestões de pergunta por perfil (paciente: próxima consulta, como remarcar, documentos, faltas, falar com a recepção; profissional: agenda de amanhã, documentos; gestor: taxa de faltas, indicadores, lista de espera) | Interface | Não |
| "Falar com a recepção/atendente" → orientação humana imediata (recepção da UBS; urgência: 192) | Interface | Não |
| Dúvida não compreendida → o próprio assistente orienta a procurar a recepção (comportamento existente, agora visível com destaque) | Backend existente | Não alterado |
| "Quero **mudar** meu horário" passa a ser entendido como remarcação (palavras acrescentadas à entrada de remarcar no `knowledge/faq.json`); antes respondia sobre lista de espera | Base lexical existente | Não |
| Resposta de agendar descreve o novo fluxo ("Marcar consulta → próximos horários") | `faq.json` | Não |
| Respostas curtas em balões, fonte citada em letra pequena, link de ação ("Ver minhas consultas"); estado "Procurando a resposta…"; erro com alternativa | Interface | Não |
| Gestor: pergunta na tela de Indicadores (mesmo endpoint de antes) | Interface | Igual ao anterior |

Limite honesto: o assistente continua baseado em regras, ML e recuperação lexical; perguntas fora da base recebem orientação de encaminhamento, não resposta inventada.
