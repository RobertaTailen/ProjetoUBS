# Servidor MCP

Entrada explícita: `python -m app.mcp_local.server`. Não é iniciada por FastAPI, worker, agentes ou iniciador Windows. Exige SDK opcional, ativação 1, DEMO 1, stdio, segredo efêmero, token válido e base sintética isolada existente.

Configuração: timeout por chamada entre 0,1 e 5 s (padrão 5), uma execução efetiva simultânea, até cinco tentativas de ferramentas por conexão, sessão de 10 a 120 s (padrão 60), 64 frames e até 16 KiB por frame recebido. JSON duplicado, framing excessivo, conteúdo não objeto e identidade/perfil adicionais no envelope de tools/call encerram a conexão. Resultados preservam os limites menores do executor. A leitura de linha é limitada antes de alocar uma linha arbitrária.

O SDK oficial fornece negociação, despacho e serialização. O adaptador fornece identidade e política. Handlers não carregam modelos nem executam código/SQL livre. Saídas de leitura têm JSON estruturado e texto JSON equivalente; erros sanitizados têm isError e código estável, sem resultado pessoal. Não há fallback de permissão ou dado inventado para compensar erro.

Logs somente em stderr. O transporte oficial protege stdout contra impressões acidentais. Cliente fecha pipes e recolhe subprocesso; EOF, excesso e watchdog de sessão são cenários de teste. Auditoria pode impedir a entrega de sucesso. O orçamento do executor é cooperativo, com interrupção SQLite; não isola código arbitrário em CPU.

A revisão encontrou permanência do processo após cancelamento com stdin aberto. Uma leitura bloqueante abandonada deixava worker AnyIO não-daemon aguardando o pipe. A tentativa intermediária de apenas usar os.read também falhou e foi preservada. A correção consulta bytes disponíveis com PeekNamedPipe no Windows e somente então lê blocos limitados; a espera sem dados é assíncrona e cancelável, sem criar worker de leitura bloqueado. O orçamento começa antes dos imports do adaptador/SDK. O teste mantém stdin aberto e exige encerramento sem aumentar seu limite. [API nativa usada](https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-peeknamedpipe).

O cliente oficial testado lê continuamente as respostas. O prazo é cooperativo; cliente malicioso que retém a leitura de stdout pode bloquear I/O do SDK. Não é sandbox rígida contra processos locais hostis; o cliente controlado usa timeout e recolhimento do processo. Exposição remota ou a clientes sem essa revisão não está liberada.

