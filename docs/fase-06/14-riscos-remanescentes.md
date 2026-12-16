# Riscos remanescentes

| Risco | Controle e limite | Próxima condição |
|---|---|---|
| identidade institucional ausente | sessão sintética backend validada; segredo no ambiente sob controle local | Gate C e revisão institucional |
| processo/operador local privilegiado | raiz resolvida, marcador, sem links múltiplos e modo existente | SO confiável; não é isolamento contra administrador ou corrida de substituição |
| SDK e dependências opcionais | versões/hashes registrados, pip check e regressão | acompanhar correções oficiais, revisar atualização antes de instalar |
| protocolo parcialmente exercitado | negociação, catálogo, sete leituras, erros e ciclo de vida reais | cliente de terceiro e conformidade mais ampla não certificados |
| watchdog cooperativo | limites de sessão/SQLite e encerramento pelo cliente | não é sandbox rígida para código arbitrário |
| auditoria indisponível | sucesso bloqueado e erro sanitizado | infraestrutura/monitoramento de produção |
| observabilidade entre processos | relatório estático claramente separado | coleta institucional segura ainda ausente |
| inferência e avaliação interna | MCP sem LLM, Gate B do modelo continua insuficiente | modelo e corpus independente avaliados separadamente |
| conhecimento lexical e emergência | controles anteriores preservados, ausência explícita e canais oficiais | revisão editorial/clínica independente; detector não é triagem |
| uso paralelo dos bancos | somente temporários e hashes antes/depois | investigar divergência por leitura, nunca restaurar |
| privacidade e escala | dados sintéticos, sem exposição de rede ou escrita | DPO, retenção, cifra, infraestrutura, usuários e ambientes adicionais |

Gate C permanece pendente. Não expor MCP remoto, dados reais, agentes generativos ou ferramentas de escrita. Não homologado pelo SUS nem pronto para produção.

