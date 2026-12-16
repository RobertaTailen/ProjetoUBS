# Observabilidade MCP

Servidor subprocesso e FastAPI têm memória independente. Não existe agregação automática entre seus contadores. Cada contexto sintético escreve eventos técnicos na auditoria de sua própria base temporária: inicialização, primeira operação protocolar autenticada, descoberta, chamadas e encerramento. Sem argumentos/resultados ou credenciais.

O cliente mede conexões negociadas, chamadas recebidas, sucesso/recusa/validação, equivalência, latência e encerramento real. O resumo estrito de avaliação em ml/relatorio_mcp.json pode ser disponibilizado no painel gerencial existente. Nenhum caminho arbitrário de relatório vem do cliente HTTP; schema e limite de arquivo impedem exibir conteúdo inesperado.

Painel: transporte, SDK instalado/ausente, inicialização separada, ausência de métricas compartilhadas e avaliação local sintética identificada por data/protocolo. Ferramentas verificadas não significam ferramentas liberadas a qualquer perfil. Conexões avaliadas não são servidores ativos; valor ausente continua null/sem avaliação.

Média/P95 são do conjunto declarado, incluindo recusas e excluindo preparação/inicialização; detalhes discriminam execução direta e MCP. RSS é fotografia por processo, não pico nem memória do Llama. Não há medição de inteligência ou geração nesta fase. Não importar ou inventar métricas de outro processo.

