# 02.4 — Situação dos 28 achados da Fase 01

| ID | Sev. | Situação | Observação |
|---|---|---|---|
| AU-01 | crítica | corrigido | [relatório](02-correcao-persistencia.md) |
| AU-02 | crítica | corrigido | [relatório](03-correcao-classificador.md) |
| AU-03 | alta | corrigido | |
| AU-04 | alta | corrigido | fila de login vale por processo |
| AU-05 | alta | corrigido | |
| AU-06 | alta | corrigido | não há cadastro de usuários para produção |
| AU-11 | alta | corrigido, com risco residual | 3 de 30 mensagens de risco não reconhecidas |
| AU-07 | média | corrigido | vale para cargas novas; o banco existente não foi alterado |
| AU-08 | média | corrigido | |
| AU-09 | média | corrigido | |
| AU-10 | média | corrigido | a expiração avança quando há leitura ou agendamento |
| AU-12 | média | corrigido, com ressalva | `requirements.lock.txt`; CI e Docker seguem intervalos |
| AU-13 | média | corrigido | |
| AU-14 | média | **parcial** | leituras auditadas; retenção e cifra dependem do DPO |
| AU-15 | média | corrigido | tarefa urgente só uma pessoa encerra |
| AU-16 | média | corrigido | aba *Pacientes* para a recepção |
| AU-17 | média | corrigido | |
| AU-18 | média | **parcial** | segurança Bearer e erros documentados; **faltam esquemas de resposta** |
| AU-19 | média | corrigido | Git local |
| AU-20 | baixa | corrigido | |
| AU-21 | baixa | corrigido | |
| AU-22 | baixa | corrigido | |
| AU-23 | baixa | corrigido | |
| AU-24 | baixa | corrigido | leitor de tela não testado |
| AU-25 | baixa | **pendente de decisão** | ver abaixo |
| AU-26 | baixa | corrigido | README, model card e versão no FHIR |
| AU-27 | baixa | corrigido | [arquitetura](07-arquitetura.md) |
| AU-28 | baixa | corrigido | não testado acessando por IP |

## Totais

| Severidade | Total | Corrigidos | Parciais | Pendentes |
|---|---|---|---|---|
| Crítica | 2 | 2 | 0 | 0 |
| Alta | 5 | 5 | 0 | 0 |
| Média | 12 | 10 | 2 | 0 |
| Baixa | 9 | 8 | 0 | 1 |

## Defeitos novos, encontrados e corrigidos nesta fase

| Defeito | Commit |
|---|---|
| Pedido de **não** cancelar recebia o link de cancelamento | `db13dee` |
| FHIR mostrava como `waitlist` um item de espera já atendido | `3bb0faf` |
| Em base de demonstração já existente, a busca ativa do ACS ficaria vazia (efeito da correção do AU-13) | `e0c1ed7` |
| Link público informava "link inválido" quando faltava conexão | `3fa94d8` |

## Decisão pendente (AU-25)

Quem agenda direto continua na lista de espera. Opções: (a) retirar da lista ao agendar o mesmo tipo de atendimento; (b) manter, porque a lista serve para **antecipar** a consulta, que é a definição do SRS. Recomendação: (b), e ao aceitar uma vaga mais cedo oferecer o cancelamento da posterior. Nada foi alterado.

## Divergência a decidir (RNF-IA-02)

A resposta de confirmação automática ainda não diz como desfazer.
