# Contratos futuros de escrita — somente projeto

Nenhuma das operações abaixo é executável ou anunciada ao LLM. A API e os formulários convencionais permanecem responsáveis por suas operações autorizadas.

Para os sete contratos candidatos, o perfil proposto é paciente autenticado com vínculo ao titular; a identidade é resolvida pelo backend e não recebida como parâmetro do modelo. Cada operação exige confirmação explícita da proposta específica. Atuação de equipe em nome de paciente precisaria de contrato e autorização separados. Idempotência, rollback, auditoria e proteção da confirmação descritos abaixo se aplicam individualmente aos sete contratos.

| Contrato candidato | Parâmetros da proposta | Revalidação e fronteira transacional | Risco e cenários essenciais |
|---|---|---|---|
| agendar_consulta | vaga_id, canal; titular do login | vaga futura/livre, tipo/dia sem duplicidade; consulta + lembretes + auditoria | dupla ocupação; concorrência e falha de COMMIT |
| confirmar_consulta | consulta_id própria | consulta ativa e futura; confirmação + tarefas + auditoria | negação/engano; estado mudou após proposta |
| cancelar_consulta | consulta_id própria e motivo administrativo opcional | futura/ativa; cancelamento + tarefas + oferta de fila + auditoria | perda de vaga; cancelamento tardio e rollback |
| remarcar_consulta | consulta_id própria, nova_vaga_id | equivalência e disponibilidade; substituição e todos os efeitos em uma transação | perder original; falha ao criar nova e concorrência |
| entrar_lista_espera | tipo_profissional; prioridade somente da equipe | vínculo, interesse e ausência de duplicidade; fila + auditoria | elevar prioridade; tipos distintos e repetição |
| aceitar_oferta | oferta_id própria | destinatário, prazo, disponibilidade, equivalência/antecipação; savepoint de substituição + fila + lembretes + auditoria | trocar consulta errada; expiração, ambiguidade e rollback |
| recusar_oferta | oferta_id própria | destinatário e oferta pendente válida; recusa + fila + próxima oferta + auditoria | perder oferta por clique informativo; repetição e concorrência |

## Proposta e confirmação

O backend preparará uma proposta com tipo de operação, parâmetros normalizados e imutáveis, identidade autenticada, resumo dos efeitos, versão do contrato, nonce aleatório, criação, expiração curta e estado de consumo. A interface apresenta os dados e as consequências; somente uma confirmação explícita e específica permite prosseguir. O modelo não confirma por conta própria.

A confirmação deverá estar vinculada à sessão/identidade e ao digest dos parâmetros. Assinatura ou armazenamento do lado do servidor impede adulteração; validade e nonce de uso único impedem expiração ignorada e reutilização. Nunca aceitar confirmação genérica, URL informativa ou texto gerado como prova de consentimento.

Na confirmação: autenticar novamente, resolver vínculo, comparar proposta, checar prazo/consumo, revalidar estado e regras; então executar o serviço numa transação. Idempotência por operação e usuário: repetição igual retorna o resultado persistido, parâmetros diferentes com mesma chave geram conflito. Consumir a proposta atomicamente com a operação. Falha reverte efeitos e preserva a consulta original. Responder sucesso somente após COMMIT.

Auditar preparação, confirmação, bloqueio, expiração e execução, com identidade técnica e metadados necessários, sem texto livre desnecessário. Revisar retenção/base legal com DPO. Testar adulteração, replay, troca de usuário, timeout após persistência, falha de auditoria, corrida, mudança de estado e banco indisponível. Estes são contratos de projeto, não uma funcionalidade liberada.
