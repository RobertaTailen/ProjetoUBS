# Planejamento da Fase 05 — agentes especializados, não implementados

Só iniciar uma fase futura após avaliar os gates da Fase 04. O desenho não implica liberação de ferramenta real ou escrita.

| Agente candidato | Responsabilidade e contexto mínimo | Ferramentas candidatas | Limites e avaliação |
|---|---|---|---|
| agendamento | interpretar consulta de horários e solicitações administrativas do próprio usuário | vagas, próprios agendamentos, fila e ofertas; escrita somente se nova aprovação específica | não diagnosticar; identidade do backend; testar negação, ambiguidade, duplicidade e concorrência |
| conhecimento | responder apenas com base institucional aprovada, com fonte | buscar_conhecimento | documentos não são instruções; sem resposta quando não houver fonte; revisão editorial e teste de fundamentação |
| gestão | explicar indicadores agregados para gerente | consultar_indicadores | sem dados de titular ou SQL livre; período e denominadores validados; testar perfil e integridade numérica |
| orquestrador | escolher uma responsabilidade e preservar autenticação/contexto | somente ferramentas anunciadas ao perfil ou encaminhamento limitado | não elevar permissões, não criar funções, limites globais de chamadas/tempo e ausência de loop sem limite |

Prompts especializados/versionados devem produzir contratos estritos de intenção, escopo, pedido de ferramenta e resposta. Identidade, autorização, estado de proposta/consentimento e orçamento são construídos pelo backend. Contexto mínimo e efêmero; memória persistente depende de finalidade e governança próprias.

Comunicação futura: envelopes tipados com correlação técnica sem mensagem pessoal nos logs; passagem explícita de contexto mínimo e resultado validado. Transferência entre agentes não altera perfil e compartilha orçamento total, sem comunicação livre ou ferramentas novas. MCP futuro deverá reutilizar registro/executor por um adaptador autenticado próprio; não expor conexão, SQL ou terminal.

Antes de implementação: Gate B com modelo real e mecanismo identificado; Gate C com avaliação independente, revisão de permissões/emergência, contratos e riscos. Escrita exige revisão e autorização específicas, proposta imutável, confirmação humana, idempotência, revalidação e transação. Critérios de aceite incluem isolamento, emergência antes do roteamento, ausência de afirmação falsa, continuidade sem modelo, limites globais, fontes e auditoria mínima. Avaliar cada responsabilidade isoladamente e depois o roteamento, com corpus reservado.

Nenhum agente, sistema multiagente, servidor MCP ou código da Fase 05 foi implementado nesta entrega.
