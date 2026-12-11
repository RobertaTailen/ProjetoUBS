# Matriz de autorização

| Ferramenta | Paciente | Profissional | Gerente |
|---|---|---|---|
| consultar_vagas | sim | não | sim |
| consultar_meus_agendamentos | próprio vínculo | não | não |
| consultar_lista_espera | próprio vínculo | não | não |
| consultar_ofertas_disponiveis | próprio vínculo | não | não |
| buscar_conhecimento | sim | sim | sim |
| consultar_indicadores | não | não | sim |
| consultar_agenda_profissional | não | próprio vínculo | não |
| qualquer escrita | não | não | não |

Recepção, ACS, integração e anônimo não recebem acesso ao novo fluxo nesta fase; seus fluxos anteriores continuam disponíveis. Essa opção restringe a superfície às três personas solicitadas. O gerente não impersona pacientes ou profissionais por ferramenta.

Autenticação Bearer na rota; contexto interno com perfil/login; resolução de `vinculos_usuario` no adaptador a cada execução. Entradas de ferramentas não possuem paciente_id, profissional_id, login ou perfil. Mesmo argumentos rejeitados não são registrados em texto na auditoria. Token inválido retorna 401; perfil de rota não autorizado retorna 403; solicitação de ferramenta sem permissão é descartada e orienta o usuário sem expor dados.

O painel técnico exige gerente e não tem botão para liberar ferramentas ou alterar modelos. Catálogo disponível significa contrato registrado para avaliação, não liberação de uso real. Gate C permanece pendente.
