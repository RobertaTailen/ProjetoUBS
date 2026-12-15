# Observabilidade

O painel gerencial informa os três agentes e contratos, ativação efetiva, responsabilidades, ferramentas/perfis e disponibilidade experimental. Contagens por agente: solicitações, falhas, fallback, encaminhamento, bloqueio, colaboração, chamadas ao modelo e estratégia. Média e P95 com tamanho da amostra; ausência de medição é null.

Separar uso local efetivo, avaliação determinística, avaliação com modelo real e simulação. Metadados não contêm pergunta, argumentos, resultados pessoais ou identidade. Métricas são voláteis no processo; não representam monitoramento operacional de produção. Bloqueios e consultas legadas atendidos antes dos agentes ficam explicitamente fora desses contadores.

Visualização do fluxo de demonstração mostra somente nomes/códigos técnicos do último percurso sem dados pessoais, prompts ou raciocínio privado. Auditoria persistente é responsabilidade do serviço, anterior à entrega de sucesso. A evidência da avaliação não é confundida com tráfego do aplicativo.

Implementado no mesmo painel: registro dos três agentes, estado experimental, contratos/perfis/ferramentas, tabelas por origem e percurso técnico da última interação. Contagem de planejamento LLM por agente inclui tentativa que esclareceu ou falhou antes da execução. Média/P95 por agente mede a etapa após planejamento; a avaliação registra separadamente a latência total da interação com modelo. Uma chamada pode ter contador de planejamento sem amostra de execução de agente. Nenhuma duração é preenchida quando não foi medida.

Navegador: 81/81 com agentes desligados e 103/103 habilitados, incluindo desktop e 375 px, fontes/cartões, colaboração e fluxo visual, sem exceções JavaScript. [Painel móvel](evidencias/telas-agentes/21-agentes-mobile.png), [colaboração móvel](evidencias/telas-agentes/20-colaboracao-mobile.png).
