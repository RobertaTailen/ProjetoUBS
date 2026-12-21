# Portal do paciente

**Problema:** o paciente (muitas vezes idoso, no celular) via uma lista cronológica sem prioridade, escolhia tipo e dia sem saber se havia vaga, recebia um aviso fixo que nunca saía e a saudação/estados usavam códigos internos.

| Melhoria | Jornada |
|---|---|
| Cartão **"Sua próxima consulta"** no topo: dia da semana por extenso, hora grande, atendimento, profissional, situação em palavras ("Falta confirmar") e as três ações com botões de 54 px (Vou comparecer · Remarcar · Cancelar consulta) | Consultar / confirmar / remarcar / cancelar |
| Oferta de antecipação promovida ao topo ("Surgiu uma vaga mais cedo!") com prazo e explicação do que será substituído | Receber oferta |
| **Marcar consulta em 2 toques:** escolher o atendimento (3 opções grandes) → "Ver próximos horários" lista os próximos 7 dias com vaga, agrupados por dia; "Prefiro escolher o dia" continua disponível | Agendar |
| Remarcação guiada: título "Remarcar consulta", tipo travado, explicação de que a consulta atual só muda após a confirmação, botão "Desistir de remarcar" | Remarcar |
| Diálogos de confirmação com o resumo ("terça, 23/12 às 03:10, com Dra. Ana") e foco inicial no botão seguro ("Não, manter") quando a ação é cancelar | Todas |
| Avisos que dizem o que aconteceu e **somem sozinhos**; erros humanizados, com "nada foi alterado" quando a falha é de rede | Todas |
| Histórico recolhido em "Consultas anteriores (n)" | Consultar |
| Lista de espera com seletor próprio e texto direto | Lista de espera |
| Assistente: 5 sugestões (próxima consulta, como remarcar, documentos, faltas, falar com a recepção), pedido de atendente responde localmente com orientação humana, dúvida não compreendida orienta a procurar a recepção; "mudar meu horário" agora é entendido como remarcação | Assistente |
| Emergência em uma linha com números de 44 px; aviso de não-triagem no rodapé | Segurança |

Sem termos de arquitetura, agentes, MCP ou modelos. Sem novas chamadas ao modelo: o pedido de falar com a recepção e os atalhos são resolvidos no cliente.
