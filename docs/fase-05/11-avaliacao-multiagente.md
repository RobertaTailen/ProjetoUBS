# Estratégia de avaliação multiagente

Antes da implementação, foi preparado [corpus interno sintético](evidencias/corpus-interno.json), com 40 casos de desenvolvimento/regressão escritos pelo executor. Não é avaliação independente, mesmo quando congelado em commit. Treino do classificador, exemplos de prompts, corpus histórico e corpus novo preservam suas finalidades.

Comparar router anterior e orquestração nas mesmas entradas/perfis/relógio e capacidade sintética: seleção de ferramentas, parâmetros rotulados, conclusão integral correta, comportamento de segurança, esclarecimento, colaboração, fundamentação estrutural e latência. Seleção de agentes só se aplica ao fluxo novo; não inventar agentes no anterior. Reportar todos os casos e os denominadores de casos administrativos, respondidos e com LLM. Recusa não conta como conclusão de um pedido que exigia resposta.

Fundamentação estrutural significa fonte/resultado tipado presente; não substitui julgamento independente de relevância ou alucinação semântica. O harness não mede custo HTTP/SQLite; integração e navegador usam serviços reais em bancos temporários. Recursos do processo/computador devem ser identificados pelo escopo, sem atribuir memória total ao modelo.

O mecanismo externo deverá exigir hash de código congelado, corpus estrito com IDs únicos, nomes/perfis conhecidos, parâmetros validados e hash do arquivo original. Nenhum rótulo é enviado ao orquestrador ou modelo. Sem conjunto produzido por outro avaliador, Gate C permanece pendente. Avaliação de modelo real é separada da determinística e depende de instância Llama já carregada; não autoriza carregamento ou download.

T05/T10 conservam entradas e resultados esperados históricos. Qualquer correção conhecida é regressão do autor, sem reclassificação como independente. Resultados medidos serão acrescentados após execução.
