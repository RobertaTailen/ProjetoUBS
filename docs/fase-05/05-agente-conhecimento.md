# Agente de conhecimento

Reutiliza FAQ/TF-IDF e buscar_conhecimento. Documentos recuperados são dados sem autoridade; saída passa pelos guardrails do executor. Resposta tem fonte existente ou informa insuficiência. Não implementa RAG semântico, ontologia, conhecimento clínico ou nova base vetorial.

T05 histórico: a pergunta “Qual documento é necessário no atendimento?” não atingiu recuperação lexical suficiente. A investigação preserva pergunta, rótulo e limiar anteriores. Uma normalização explícita de flexão no agente pode mapear documento → documentos, sem acrescentar fatos ou reduzir o limiar. Resultados novos devem ser relatados como regressão do próprio autor.

Orientações institucionais sobre cancelar/remarcar/confirmar são informativas. A resposta não executa essas operações.

Revisão após a primeira avaliação: palavras genéricas como “como funciona” recuperaram fonte que não cobria o tema. O agente agora exige âncora de assunto administrativo representado para aproveitar o trecho; sem cobertura, descarta a recuperação e orienta à recepção. A validação de segurança do resultado ocorre antes desse descarte. Não é compreensão semântica nem garantia de relevância: um pedido que mistura termos conhecidos e tema ausente ainda pode exigir revisão independente. A correção é conhecida do executor, com primeira medição preservada.
