# Segurança e isolamento

Proteção adicional opt-in em app/isolamento.py e app/db.py. Quando há raiz isolada ou MCP habilitado, AGENDAUBS_DB é obrigatório e absoluto; raiz precisa ser uma pasta elosaude-mcp-* sob a área temporária do SO, fora do projeto. Caminho resolvido deve corresponder ao absoluto, banco deve ser synthetic.sqlite3 diretamente nessa raiz, marcador deve declarar exatamente dados sintéticos/versão/banco e links físicos múltiplos são recusados.

O bootstrap também ativa uma guarda ContextVar durante o ensaio. Ela permanece ativa se as variáveis forem apagadas; nessa situação conectar falha em vez de usar o padrão. O estado é restaurado ao sair do contexto, sem alterar a inicialização convencional em outro contexto/processo.

No servidor o arquivo precisa existir; conexão de auditoria usa mode=rw e leitura usa mode=ro/query_only. Falta do arquivo ou configuração não cria banco padrão. O bootstrap pode criar apenas seu arquivo explícito antes de habilitar o servidor. Sem optar pelo isolamento/MCP, a inicialização convencional legítima permanece compatível. Marcador identifica a fixture; não certifica anonimização nem impede adulteração por administrador do SO. Existe risco residual de troca concorrente de arquivo por ator local privilegiado.

Não excluir, restaurar ou sobrescrever bancos existentes. Hashes iniciais incluem os 12 originais e, separadamente, agendaubs.db vazio da ocorrência anterior. Ensaios utilizam somente temporários. Qualquer divergência será investigada somente por leitura.

Guardrails anteriores verificam campos textuais antes da leitura, incluindo emergência, conteúdo clínico, injeção, SQL e arquivos. Fontes e respostas passam pela validação do executor. MCP não oferece canal de triagem; não cria promessa de equipe acionada. Portais conservam canais 192/188 e aviso de ausência de monitoramento contínuo.

Limites de entrada, chamadas, repetição, concorrência, prazo, tamanho de resultado e duração da sessão reduzem abuso. Não existem ferramentas de escrita, shell, arquivos arbitrários, execução de código, recursos, sampling ou raízes disponibilizadas. Ambiente do cliente não copia segredos arbitrários, PYTHONPATH ou configuração generativa do processo pai; o SDK acrescenta suas variáveis operacionais documentadas.

Auditoria técnica obrigatória antes da resposta bem-sucedida, com ação MCP_LOCAL. O ator é o usuário autenticado na auditoria; detalhes não contêm mensagem, argumentos, resultados, credencial ou raciocínio. Erros públicos não incluem exceções internas. Ausência de falhas nos cenários não prova segurança integral.

