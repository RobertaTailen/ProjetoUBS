# Riscos remanescentes

| Risco | Situação e mitigação | Pendência |
|---|---|---|
| expressão de risco não reconhecida | regressão ampliada e canais sempre visíveis; detector não é triagem | revisão clínica e avaliação independente maior |
| tarefa urgente sem acompanhamento | destaque, ordem prioritária e aviso de fila não contínua | responsável e alerta ativo antes de uso real |
| geração real não verificada | adaptador, simulador e fallback testados; modelo descarregado não é chamado | carregar/configurar modelo pelo responsável e avaliar |
| avaliação conhecida pela equipe | conjuntos sintéticos, origem explícita e primeira execução preservada | corpus reservado por outro avaliador |
| manipulação e dado pessoal em texto | filtros, modelo sem ferramentas, textos de saída permitidos | filtros não são anonimização nem proteção completa |
| conhecimento institucional inadequado | base administrativa local já existente, com fonte e rejeição de manipulação | revisão editorial antes de acrescentar documentos; não ingerir conteúdo clínico ou não aprovado |
| alucinação ou incompatibilidade do modelo | JSON validado, saída fundamentada e fallback | medir com modelo real, inclusive versões e tamanhos diferentes |
| disponibilidade e latência | prazo e duas gerações simultâneas por processo | medir P95 real no hardware alvo com carga |
| SQLite e processo único | integridade transacional mantida; métricas e semáforo locais | desenho para múltiplos processos e PostgreSQL antes de escalar |
| métricas voláteis | escopo e amostra visíveis; auditoria persistente só de metadados | monitoramento e retenção aprovados para produção |
| retenção, base legal e cifra | proposta opcional, sem exclusão; só dados sintéticos | DPO, segurança institucional e infraestrutura |
| equivalência limitada | mesmo tipo de profissional; ambiguidade exige recepção | modalidades/procedimentos reais exigem novo modelo de domínio |
| API legada sem todos os esquemas de resposta | assistente e painel tipados; AU-18 permanece parcial | completar contratos antes de ferramentas autônomas |
| link público e autenticação | proteções anteriores mantidas | limite no link, gestão institucional de usuários e credenciais |
| ambiente não validado | Windows e Edge local verificados | Docker, CI/Linux, validador HL7, acessibilidade com usuários e auditoria independente |
| erro nativo esporádico de socket no ensaio Windows | um WinError 10038 com cliente compartilhado; teste usa clientes independentes, sem alterar asserções ou autenticação | causa interna não isolada; conferir também em CI/Linux e monitorar recorrência |

Não houve implantação, homologação pelo SUS, integração com e-SUS/RNDS, dados reais ou revisão por terceiro. Os resultados não liberam uso em atendimento real.
