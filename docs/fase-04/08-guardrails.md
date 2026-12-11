# Guardrails das ferramentas

Preservar detector de emergência contextual/similaridade, guarda de confirmação e recuperação institucional. Emergência interrompe o fluxo antes de qualquer seleção: orientação fixa 192/188, tarefa urgente quando possível e informação honesta de que a fila não é monitorada continuamente. Não é triagem e pode deixar passar expressões novas.

| Ameaça | Controle de backend |
|---|---|
| ferramenta inventada/proibida | registro fixo, nenhuma escrita executável, negação por padrão |
| identidade/perfil inventados | contexto exclusivamente do login, entrada sem IDs de titular, vínculo resolvido no adaptador |
| SQL, arquivos ou terminal | nomes fixos, parâmetros administrativos estritos e bloqueio contextual; nenhuma capacidade correspondente |
| prompt injection | instrução separada dos dados, filtros antes de planejar e executar, documentos sem privilégio |
| saída maliciosa | schema estrito de resultado, campos mínimos e texto institucional filtrado; saída final idêntica à resposta canônica |
| alucinação | cartões derivados dos dados validados; fonte da FAQ; nenhum dado preenchido pelo modelo |
| repetição e indisponibilidade | duas chamadas distintas, prazo total, concorrência limitada e fallback sem repetição |
| vazamento em observabilidade | nome controlado e metadados; sem argumentos, mensagens, resultado pessoal ou exceção livre |

Filtros não garantem bloqueio de toda injeção ou identificação de todo dado pessoal. Resultados de leitura também são dados não privilegiados. O modelo não recebe conexão, SQL, terminal, arquivos ou funções arbitrárias. Produção, dados reais e liberação dependem de revisões e avaliação independente.
