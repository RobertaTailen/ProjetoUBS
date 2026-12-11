# Diagnóstico antes da otimização

Analisados relatórios das fases 01–04, avaliação, sondagem bruta, registro, executor, permissões, fluxo, classificador, FAQ e planejamento da Fase 05. As evidências anteriores permanecem em `../fase-04/evidencias/`.

Constatações verificáveis no código e nos dados anteriores:

- `tools/flow.py` exige duas gerações: planejar e reproduzir literalmente a resposta canônica já montada em Python. A segunda etapa não acrescenta fatos autorizados; divergências causaram quatro rejeições nas onze tentativas finais anteriores.
- A alternativa estruturada acrescenta o catálogo completo permitido ao perfil, além do schema genérico do plano. A sonda estruturada usou 1209 tokens de entrada e 44 de saída (25,81 s), contra 430/7 na tentativa nativa (12,70 s). São requisições diferentes: isso não isola causalmente o efeito do tamanho do prompt.
- JSON válido não implica intenção correta: três sondas compactas anteriores erraram a intenção. Portanto apenas reduzir tokens não resolve a seleção.
- O plano genérico permite argumentos que o modelo precisa inferir. Faltava extração explícita de datas relativas; erros e períodos inválidos causaram recusas.
- Classificador existente distingue confirmar/cancelar/remarcar/outro, não sete ferramentas. Sua confiança não autoriza novas leituras nem escritas.
- O RAG já retorna um único trecho aprovado com fonte. Tornar sua repetição por LLM obrigatória aumenta custo e introduz rejeição literal sem necessidade.
- Fotografias de 85–93% de memória são do computador todo. Não há medição isolada de modelo, TTFT ou pico que permita atribuir toda a latência à quantidade de parâmetros ou à memória.

Hipóteses a medir: uma seleção compacta com candidatos restritos reduz o trabalho de entrada; remover a geração de apresentação reduz chamadas; regras e extração local resolvem casos conhecidos. A mudança da janela carregada para 2048 e a quantização Q4_K_M não serão executadas automaticamente, portanto nenhum ganho será atribuído a elas.

Medição nova deverá separar construção/validação, extração, executor (inclui validação e recuperação, quando aplicável), geração e interação. TTFT e tokens/s de decodificação ficam indisponíveis no transporte não streaming; tokens de saída divididos pelo tempo total serão identificados apenas como vazão efetiva. Não trocar ausência de medida por zero.
