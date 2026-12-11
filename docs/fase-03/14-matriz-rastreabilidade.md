# Requisitos e rastreabilidade da Fase 03

Complemento técnico do SRS; o original em `projeto-original/` foi preservado. Os requisitos das fases anteriores continuam em vigor, respeitando as divergências documentadas em `docs/PRODUTO.md`.

| Requisito | Critério de aceite | Componente | Verificação |
|---|---|---|---|
| RF-AI-001 interpretar sem escrever | intenção e navegação não alteram consulta | `ia/service`, `servicos/comunicacao` | `test_assistente_interpreta_sem_escrever_consultas` |
| RF-AI-002 provedores intercambiáveis | LM Studio e simulador cumprem o contrato; fallback funciona | `ia/provedor`, `providers` | `test_ai_core` |
| RF-AI-003 conhecimento com fonte | texto corresponde ao trecho recuperado; ausência não inventa | `ia/assistente`, `guardrails` | `test_fonte_institucional_usa_texto_exato` |
| RF-AI-004 orientação administrativa | portal existente encaminha para formulários ou recepção | `rotas/portal`, `service` | `test_ai_integracao`, navegador |
| RF-AI-005 gerência de IA | só gerente lê estado, métricas e avaliação | `rotas/ia`, `gestao_ia` | `test_painel_exclusivo_do_gerente` |
| RF-AI-006 emergência independente | risco antecede modelos; consulta preservada; orientação mesmo com falha de registro | `emergencia`, `comunicacao` | `test_emergencia`, `test_fase03_funcional` |
| RF-AI-007 antecipação equivalente | aceite mais cedo substitui uma consulta equivalente em transação; falha preserva tudo | `lista_espera`, `ofertas` | testes de antecipação e revalidação |
| RF-AI-008 correção de confirmação | mensagem e telas explicam como corrigir, remarcar e cancelar; leitura não cancela | `regras`, telas | CT-102 atualizado e teste informativo |
| RNF-AI-001 transporte local | recusar host externo, credencial, proxy e redirecionamento | `config`, `providers/lmstudio` | testes de URL e HTTP |
| RNF-AI-002 contrato estrito | JSON inválido, campo extra, tipo errado, contradição ou fonte inventada usa fallback | `contratos`, `guardrails` | testes parametrizados |
| RNF-AI-003 resiliência | modelo descarregado não recebe POST; limite de concorrência e prazo | `lmstudio`, `service` | testes de prazo, concorrência e falha |
| RNF-AI-004 privacidade | dados do histórico não entram no prompt; metadados sem texto | `comunicacao`, `telemetria` | testes de histórico e auditoria |
| RNF-AI-005 retenção pendente | nenhum registro antigo é excluído; configuração não aprova política | `privacidade` | teste de preservação de textos antigos |
| RNF-AI-006 avaliação honesta | distinguir real/simulado/pendente; manter conjuntos e limitações | `ml/avaliar_ai_core` | relatório e verificação de conjuntos |
| RNF-AI-007 arquitetura | IA sem banco, rotas ou casos de uso; sem ciclos | pacote `ia` | `test_arquitetura` |
| RNF-AI-008 compatibilidade | rotas anteriores mantidas; FHIR só leitura; novas rotas gerenciais GET | API e FHIR | suíte anterior e comparação OpenAPI |

## Regras afetadas

RN-09' permanece: só o classificador com guarda autoriza confirmação no webhook; nunca cancelamento por mensagem. RN-10 permanece e ganha precedência inclusive sobre o classificador. RN-14: lista de espera pode coexistir com consulta para antecipação equivalente; aceite substitui uma única consulta futura posterior, sem duplicidade. RN-15: interpretação generativa nunca autoriza nem inicia escrita administrativa. RN-16: prazos e base legal dependem do DPO; nenhuma exclusão é iniciada nesta fase.

Aula 01/02: decomposição, funções, estruturas e validações. Aula 03: incremento com baseline, requisitos, critérios, testes e riscos. Aula 04: monólito modular, responsabilidades, invariantes, C4 e ADRs. Aula 05: HTTP, autorização, contratos e interoperabilidade. Nenhum material original foi alterado ou redistribuído.
