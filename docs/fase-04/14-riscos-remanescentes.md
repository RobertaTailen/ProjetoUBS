# Riscos remanescentes

| Risco | Controle nesta fase | Pendência |
|---|---|---|
| interpretação real inadequada e Tool Calling nativo não demonstrado | Llama executou alternativa JSON Schema, com seleção 3/14 e fundamentação 7/11; saídas recusadas e fallback | adequação de seleção, negação, RAG e latência antes de atender Gate B; não carregar Qwen |
| avaliação produzida pelo executor | corpus sintético e fixture identificados; métricas reais separadas e recontagem rastreável | avaliação independente antes do Gate C; recontagem não cria independência |
| seleção semanticamente errada ou desnecessária | catálogo filtrado, autorização repetida, resultados mínimos e validação | medir negações, parâmetros relativos, omissões e chamadas supérfluas com modelo real |
| risco à vida não reconhecido | detector anterior preservado e canais visíveis; precedência sobre ferramentas | revisão adequada, expressões novas e avaliação independente; não é triagem |
| fila urgente sem alguém acompanhando | orientação honesta, tarefa quando possível, aviso de fila não contínua | responsável, alerta ativo e operação humana |
| resultado de leitura muda após a resposta | snapshot sem reserva ou escrita; formulários revalidam a operação | não prometer vaga garantida; testar concorrência na futura proposta |
| inferência recebe dados pessoais | aplicativo não ativa ferramentas reais; resultados de avaliação são sintéticos e mínimos | base legal, finalidade, DPO e necessidade antes de qualquer dado real |
| injeção não reconhecida pelos filtros | contrato estrito, ausência de ferramentas perigosas, texto final canônico | filtros não eliminam toda manipulação; revisão de fontes e avaliação adversarial maior |
| timeout não é isolamento rígido de CPU | prazo monotônico, SQLite com progress_handler, transporte limitado, sem loop | callback Python confiável não é interrompido à força; servidor pode continuar inferência após desconexão |
| métricas voláteis/escopos diferentes | processo/amostra explícitos e auditoria transacional mínima | observabilidade distribuída, retenção e escala |
| contratos legados incompletos | ferramentas têm schemas próprios de entrada/saída | AU-18 permanece parcial para a API inteira |
| identidade, privacidade e infraestrutura de produção | somente demonstração local, nenhum dado real ou novo serviço externo | gestão institucional, cifra, TLS, retenção/base legal, limites de links |
| diferenças de ambiente | execução Windows/Python 3.13/Edge | CI/Linux/Docker, validador oficial HL7, dispositivos reais e acessibilidade com usuários |
| saturação de recursos | antes da inferência, medição encontrou 98% da memória em uso; nas sondas de Llama, 85–93% do sistema; uma geração por processo e execução sequencial | capacidade do equipamento; fotografias não isolam consumo/pico do modelo; não alterar configuração global ou carregar Qwen |

A nova API do assistente não resolve os riscos institucionais anteriores. Nenhuma operação autônoma de escrita, agente, MCP, provedor externo, envio de mensagem, publicação ou homologação SUS foi acrescentado. Os resultados não liberam produção.
