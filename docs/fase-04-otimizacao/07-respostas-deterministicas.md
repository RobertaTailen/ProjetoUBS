# Respostas determinísticas

Reutiliza `tools/render.py`, com fontes, cartões, paginação limitada e estado vazio. Texto deriva somente dos resultados tipados do executor. Consultas não ganham nomes ou dados de terceiros; indicadores sem base não ganham taxa artificial. A consulta não reserva vaga ou altera estado.

Não há chamada ao LLM para repetir o texto. Isso remove uma etapa obrigatória anterior e a possibilidade de rejeição por divergência literal nessa etapa. Não demonstra melhoria intrínseca da linguagem do modelo.

Uma geração de apresentação dispensada é contada apenas após leitura concluída; é consequência do fluxo anterior conhecido. O contador “sem chamada ao modelo” conta observações reais e não presume que todas essas mensagens teriam exigido inferência anteriormente. A redução efetiva entre estratégias é medida no mesmo corpus.
