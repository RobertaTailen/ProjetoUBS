# Fallback e resiliência

O sistema já possui classificador, recuperação institucional, navegação convencional e recepção. O AI Core reutiliza esses caminhos quando não pode gerar com segurança. Não produz conteúdo inventado para esconder falha.

São tratados: servidor desligado, estado do modelo desconhecido, modelo descarregado, timeout, conexão interrompida, erro HTTP, redirecionamento, JSON inválido, saída truncada, schema incompatível, ferramenta sugerida, modelo de resposta diferente e resposta não fundamentada.

Há no máximo duas operações simultâneas de geração por processo; sem vaga, o fallback é imediato. Não existe fila de espera infinita nem repetição de geração. O orçamento de geração inclui consulta de disponibilidade e chamada de inferência; cada leitura verifica o prazo. A sondagem usa no máximo três segundos por endpoint e admite apenas as duas variantes de API nativa conhecidas.

O corpo HTTP fica limitado a 65.536 bytes e o conteúdo do modelo a 8.000 caracteres. Proxies do ambiente e redirecionamentos são desabilitados. Autenticação, portais, FHIR e operações convencionais não dependem do LLM. O status gerencial distingue geração desligada, modelo não configurado, modelo não carregado e indisponibilidade.

O timeout de socket e a verificação de prazo não equivalem a um limite rígido de CPU do processo. O limite de concorrência vale para chamadas ativas do cliente; desconectar não garante que o servidor interrompa imediatamente uma inferência em andamento. Uma implantação real requer monitoramento e infraestrutura apropriada. O simulador e o servidor HTTP local dos testes validam a degradação; não representam velocidade de um modelo real.
