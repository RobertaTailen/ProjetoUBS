# Planejamento da Fase 04 — não executada

Objetivo futuro: Function Calling e ferramentas do EloSaúde, começando por leitura. Nenhuma ferramenta autônoma foi implementada na Fase 03.

| Ferramenta candidata | Tipo | Pré-condições específicas |
|---|---|---|
| consultar vagas | leitura | data/tipo válidos, resposta tipada, disponibilidade calculada no serviço |
| consultar agendamentos | leitura | paciente vinculado ao login; nunca aceitar identidade do prompt |
| consultar informações institucionais | leitura | fonte/versionamento e resposta não inventada |
| consultar indicadores | leitura | autorização gerencial e período válido |
| agendar | escrita | vaga revalidada, confirmação explícita, idempotência e índice único |
| confirmar | escrita | consulta própria/futura, confirmação humana e estado revalidado |
| cancelar | escrita | confirmação específica da perda da vaga e dos efeitos na fila |
| remarcar | escrita | equivalência, disponibilidade e substituição atômica com rollback |
| lista de espera | escrita | tipo, interesse e prioridade definida pela equipe; aceite transacional |

Gates antes de liberar: modelo real avaliado, corpus independente, revisão dos riscos de emergência e alerta humano, contratos completos (AU-18), autorização em cada ferramenta e gestão de identidade adequada. Começar em modo sombra e somente leitura. Escrever requer confirmação humana vinculada a parâmetros imutáveis e validade curta; o modelo nunca confirma a própria sugestão.

Cada execução precisará de autorização baseada no login, validação de entradas e saída, vínculo de identidade, chave de idempotência, auditoria sem texto sensível e fronteira transacional no serviço. Revalidar disponibilidade e estado no momento da execução; falha preserva o registro anterior. Texto do usuário, documentos e resposta do LLM não poderão elevar privilégios.

MCP, agentes, memória, RAG vetorial, ontologia e predição dependem de casos de uso e governança posteriores. Este documento é planejamento; a implementação encerra na Fase 03.
