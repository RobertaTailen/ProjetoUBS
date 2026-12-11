# Configuração local e limites

A listagem inicial desta execução confirmou somente `llama-3.2-1b-instruct` carregado: Q8_0, 1321079232 bytes, contexto 8192. O único Q4_K_M listado pertence ao modelo de embeddings Nomic, descarregado. Não há quantização Q4_K_M de Llama instalada na listagem recebida. Nenhum download ou carregamento foi solicitado pelo executor.

Seleção compacta experimental: temperatura 0, máximo 128 tokens, prazo total de 10 segundos, uma geração compartilhada por processo, sem repetição. Não há segunda geração de apresentação. Transporte local anterior é reutilizado: sem proxy, redirecionamento, URL fornecida pelo paciente ou carregamento automático.

Procedimento manual futuro para comparar janela de 2048: encerrar qualquer ensaio; no LM Studio selecionar apenas o Llama existente, descarregá-lo pela interface e ajustar o contexto de carregamento para 2048 antes de carregá-lo novamente. Verificar pela listagem nativa que só uma instância está carregada e que o contexto efetivo é 2048. Medir o mesmo corpus e guardar uma evidência separada. Essa operação não foi executada nesta fase e não se presume ganho. Não selecionar Qwen ou Nomic.

Q4_K_M do próprio Llama poderia ser investigado futuramente mediante autorização para download, com nova avaliação de qualidade. A quantização instalada Q8_0 foi preservada.

A listagem também anuncia `parallel=4` no servidor carregado. Essa configuração não foi alterada; o cliente limita a uma geração por processo. Não foi isolado o custo de memória desses slots, do cache ou da janela, portanto não atribuir o uso total ao tamanho dos pesos.

As fotografias de memória são do computador inteiro. Ensaios reais param em uso físico de 95% ou menos de 500 MiB disponíveis. Timeout também interrompe a sequência de inferência: o servidor pode continuar gerando após a desconexão; não iniciar outro roteiro automaticamente.
