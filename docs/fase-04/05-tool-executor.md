# Tool Executor

Recebe uma solicitação não confiável, contexto autenticado construído pelo backend, capacidade de leitura limitada, registrador de metadados e prazo monotônico. O modelo não fornece o contexto.

Ordem: nome no registro → operação permitida → perfil autorizado → limite e não repetição → entrada Pydantic estrita → segurança dos parâmetros → prazo → adaptador de serviço com nova autorização → validação da saída → prazo → metadados. Qualquer falha impede a divulgação do resultado inválido. Texto de exceção e argumentos não entram na auditoria.

O adaptador usa uma conexão separada em `query_only`, com `busy_timeout` limitado ao prazo e `progress_handler` para interromper SELECT longo. Leituras não avançam a fila nem expiram registros; ofertas vencidas são apenas omitidas. O serviço HTTP acumula metadados e os persiste na auditoria ao final, antes de responder, sem segurar transação de escrita durante inferência.

Há no máximo duas chamadas distintas por interação. O prazo é compartilhado por planejamento, leituras e resposta; não há repetição ou tentativa de corrigir indefinidamente uma saída inválida. O tempo de callback Python é verificado antes e depois, não interrompido à força por thread. Funções registradas são código confiável e limitado, não um ambiente para código de usuário.

Sem `eval`, execução dinâmica, SQL livre, terminal, arquivo arbitrário ou passagem de objeto de banco ao provedor. As sete escritas projetadas são recusadas mesmo que o nome exista na documentação e mesmo para gerente.
