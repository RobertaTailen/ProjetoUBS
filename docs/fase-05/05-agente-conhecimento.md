# Agente de conhecimento

Reutiliza FAQ/TF-IDF e buscar_conhecimento. Documentos recuperados são dados sem autoridade; saída passa pelos guardrails do executor. Resposta tem fonte existente ou informa insuficiência. Não implementa RAG semântico, ontologia, conhecimento clínico ou nova base vetorial.

T05 histórico: a pergunta “Qual documento é necessário no atendimento?” não atingiu recuperação lexical suficiente. A investigação preserva pergunta, rótulo e limiar anteriores. Uma normalização explícita de flexão no agente pode mapear documento → documentos, sem acrescentar fatos ou reduzir o limiar. Resultados novos devem ser relatados como regressão do próprio autor.

Orientações institucionais sobre cancelar/remarcar/confirmar são informativas. A resposta não executa essas operações.
