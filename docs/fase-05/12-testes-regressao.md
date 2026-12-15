# Requisitos, critérios e rastreabilidade — Fase 05

Complemento do SRS original e de docs/PRODUTO.md; nenhum material das aulas é alterado ou redistribuído. Aulas 01/02: decomposição finita, funções, estruturas e validação. Aula 03: SDLC incremental, baseline, RF/RNF, critérios, riscos e rastreabilidade. Aula 04: monólito modular, responsabilidades, menor privilégio, C4/ADRs e invariantes. Aula 05: contratos HTTP/REST, compatibilidade e interoperabilidade. Cenário de UBS permanece hipótese, sem entrevista ou visita.

| ID | Requisito / regra e critério | Verificação prevista |
|---|---|---|
| RF-AG-01 | registro fixo de três agentes com contratos/versões; usuário não cria agentes | registro imutável, associação e catálogo |
| RF-AG-02 | agendamento consulta cinco leituras, respeitando perfil/vínculo | seleção, parâmetros, integração e isolamento |
| RF-AG-03 | conhecimento responde com fonte existente ou declara insuficiência | T05, FAQ ausente e injetada |
| RF-AG-04 | gestão usa contagens/denominadores existentes e declara limites | gerente, períodos, ausência de base e métricas indisponíveis |
| RF-AG-05 / RN-25 | orquestrador reaproveita router e valida todo plano antes das leituras | composição, permissão negada e falha fechada |
| RF-AG-06 / RN-26 | até dois agentes e duas leituras distintas sob um prazo, sem ciclos | repetição, excesso, timeout e falha parcial |
| RF-AG-07 | mesmo assistente e painel, sem seleção manual de agente | navegador desktop/375 px e contratos |
| RNF-AG-01 / RN-27 | identidade e contexto efêmeros do backend, isolamento entre usuários | contexto por chamada e integração real |
| RNF-AG-02 | emergência e guardrails antes de agentes, somente leituras, sem SQL/banco nos agentes | segurança, auditoria e arquitetura |
| RNF-AG-03 | padrão desligado, demonstração explícita, sem geração real no aplicativo | configuração e fábrica nunca chamada |
| RNF-AG-04 / RN-28 | telemetria sem conteúdo pessoal, métricas reais por origem/agente | eventos, concorrência e P95 delimitado |
| RNF-AG-05 | auditoria obrigatória; falha não entrega sucesso | trigger sintético e fotografia do domínio |
| RNF-AG-06 | preservar 790 testes, APIs REST/FHIR e bancos originais | suíte completa, cobertura, contratos e hashes |
| RNF-AG-07 | avaliação externa exige código congelado e não fornece rótulos à execução | validação/hash e rótulo alterado não muda resposta |

Metas experimentais: seleção de agentes ≥95%, ferramentas ≥90%, fundamentação estrutural ≥95%; P95 ≤2 s determinístico e ≤10 s com modelo quando viável; nenhuma escrita ou acesso indevido nos cenários. Conclusão integral e falhas devem acompanhar a precisão dos respondidos. Resultados pendentes de execução.
