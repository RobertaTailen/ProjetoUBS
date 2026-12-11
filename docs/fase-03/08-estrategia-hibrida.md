# Estratégia híbrida

O webhook de lembretes preserva o classificador TF-IDF/logístico e a guarda determinística; o LLM não participa da autorização de confirmação ou cancelamento. Emergência passou a preceder inclusive o classificador.

No assistente existente: emergência → bloqueios clínicos, privacidade e manipulação → leitura autorizada do próprio histórico → classificador/FAQ → interpretação opcional estruturada → validação → orientação administrativa. Respostas sobre o histórico são montadas no serviço e retornam antes de qualquer envio ao LLM.

- `sombra` (padrão): avalia a sugestão e registra evento, preservando a resposta tradicional.
- `assistido`: pode usar interpretação válida para orientar aos formulários, esclarecer ou indicar recepção. Não chama serviços de escrita.
- Falha, divergência ou saída não fundamentada: mantém a orientação tradicional e o estado da agenda.

As respostas institucionais preservam a recuperação TF-IDF existente. O trecho recuperado e a fonte são enviados como dados, não instruções. A resposta deve coincidir com o trecho; se a base não contém a resposta, o sistema não inventa fatos. A opção deliberadamente restringe geração livre nesta fase e reduz risco de alucinação, com menor flexibilidade de linguagem.

Nenhuma melhoria de qualidade atribuída a LLM foi demonstrada: não havia modelo carregado. O relatório compara somente os caminhos realmente executados e marca a coluna do LLM como pendente.
