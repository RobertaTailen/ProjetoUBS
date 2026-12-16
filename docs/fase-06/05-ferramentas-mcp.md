# Ferramentas MCP

As sete definições vêm de `app/ia/tools/registry.py`; schemas Pydantic e versões permanecem iguais. Descoberta inclui descrição, inputSchema, outputSchema, versão e restrição em metadata, com readOnlyHint verdadeiro, destructiveHint falso, idempotentHint verdadeiro e openWorldHint falso. Hints são descritivos, não mecanismos de autorização.

| Ferramenta | Perfil | Escopo e limite |
|---|---|---|
| consultar_vagas | paciente, gerente | até sete dias, dez itens, filtros anteriores, sem expirar ofertas |
| consultar_meus_agendamentos | paciente | próprio vínculo, dez itens, situação suportada |
| consultar_lista_espera | paciente | própria fila, dez itens |
| consultar_ofertas_disponiveis | paciente | próprias ofertas válidas, dez itens; nunca aceita/recusa |
| buscar_conhecimento | paciente, profissional, gerente | um trecho FAQ existente e sua fonte |
| consultar_indicadores | gerente | período de até 31 dias e contagens já expostas |
| consultar_agenda_profissional | profissional | próprio vínculo, dia e dez itens |

Nenhum ID de paciente ou profissional é argumento. Recepção, ACS e integração não recebem esse contexto MCP experimental; mantêm os fluxos anteriores. Ausência e truncamento são devolvidos pelo contrato, sem inventar horários ou indicadores. Escritas continuam nomes bloqueados, ausentes do catálogo.

Cada chamada usa um Executor novo para uma interação de leitura; os limites anteriores de cada executor permanecem. Acima dele, a sessão MCP limita cinco tentativas no total e impede a repetição do mesmo nome/argumentos. Não altera o limite de duas leituras do orquestrador interno.

