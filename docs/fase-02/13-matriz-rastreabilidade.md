# Matriz de rastreabilidade

Identificadores do SRS original. Situação **neste repositório**: ✅ atendido e testado · ◐ parcial · ✗ não implementado · — não verificável neste ambiente.

## Requisitos funcionais

| ID | Resumo | Sit. | Componente | Testes |
|---|---|---|---|---|
| RF-001 | paciente por CNS/CPF | ✅ | `servicos/cadastro` | `test_api`, `test_correcoes` |
| RF-002 | abrir agenda | ✅ | `servicos/agendamento` | `test_api` |
| RF-003 | vagas livres | ✅ | idem | `test_api`, carga |
| RF-010, 011 | agendar, sem duplicidade | ✅ | idem | `test_api`, `test_persistencia` |
| RF-020 | lembretes 48h/24h | ◐ programados; **sem envio** | `servicos/comunicacao` | `test_api` |
| RF-021 | confirmar/cancelar pelo link | ✅ | `servicos/agendamento` | `test_api`, navegador |
| RF-022 | destacar sem confirmação | ✅ | `servicos/comunicacao` | `test_api` |
| RF-030, 031 | liberar e ofertar vaga | ✅ | `servicos/ofertas` | `test_api`, `test_ofertas` |
| RF-032 | lista de espera | ✅ | `servicos/lista_espera` | `test_api`, `test_portal` |
| RF-040 | presença ou falta | ✅ | `servicos/agendamento` | `test_api` |
| RF-041 | faltosos por microárea | ✅ | `servicos/gestao` | `test_api`, `test_correcoes` |
| RF-050 | indicadores | ✅ | idem | `test_api`, `test_ofertas` |
| RF-060 | auditoria | ✅ | `comum` | `test_api`, `test_correcoes` |
| RF-061 | relatório do titular | ✗ | | |
| RF-070 | autosserviço do paciente | ✅ | `rotas/portal` | `test_portal`, navegador |
| RF-090 | interpretar resposta | ✅ | `ia/classificador` | `test_api`, avaliações |
| RF-091 | agir com confiança alta | ◐ confirma com guarda; **não** cancela sozinho | `ia/guarda` | `test_guarda` |
| RF-092 | tarefas para a recepção | ✅ | `servicos/tarefas` | `test_api`, `test_mensagens` |
| RF-093 | resultado da tarefa | ✅ | `servicos/comunicacao` | `test_api` |
| RF-094 | indicadores da IA | ✅ | `servicos/gestao` | `test_api` |

## Requisitos não funcionais

| ID | Sit. | Observação |
|---|---|---|
| RNF-SEC-01 TLS e AES | ✗ | depende da implantação |
| RNF-SEC-02 acesso por perfil | ✅ | `test_seguranca_auth`, `test_portal`, varredura |
| RNF-SEC-04 limite de tentativas | ◐ | login sim; link público não |
| RNF-PRIV-01 mensagem mínima | ✅ | `test_api` |
| RNF-PRIV-02 mascarar e auditar leitura | ◐ | tela mascara; a API entrega CPF/CNS completos à equipe |
| RNF-PRIV-03 retenção de 90 dias | ✗ | depende do DPO |
| RNF-PERF-01 | ✅ | [12-desempenho](12-desempenho.md) |
| RNF-AVAIL-01, REL-01 | — | sem produção nem provedor |
| RNF-INT-01 OpenAPI e RFC 9457 | ◐ | faltam esquemas de resposta |
| RNF-INT-02 idempotência | ✅ | `test_api`, `test_mensagens` |
| RNF-INT-03 FHIR R4 | ◐ | sem validador oficial |
| RNF-USA-01 4 telas, WCAG AA | — | sem teste com usuários |
| RNF-MAINT-01 cobertura ≥ 80% | ✅ | [11-testes-regressao](11-testes-regressao.md) |
| RNF-AUD-01 auditoria só inclusão | ◐ | gatilhos sim; retenção não definida |
| RNF-OBS-01 X-Request-ID | ✅ | `test_api`, `test_correcoes` |
| RNF-OBS-02 observabilidade clínica | ✗ | |
| RNF-ARQ-01 fronteiras de contexto | ◐ | camadas verificadas; posse de tabelas não |
| RNF-IA-01 precisão ≥ 95% | ◐ | sintético; reavaliar com mensagens reais |
| RNF-IA-02 registro e como desfazer | ◐ | registro sim; texto de desfazer não |
| RNF-IA-03 só o texto | ✅ | `ia/` não recebe outros dados |

## Regras e metas

RN-01 a RN-08: ✅ (`regras.py`, `test_api`). RN-09: substituída por RN-09' ([produto](../PRODUTO.md)). RN-10 a RN-13: ✅ (`test_emergencia`, `test_correcoes`, `test_seguranca_auth`). Metas M1 a M3: — sem uso real.
