# Riscos remanescentes

| Risco | Evidência/controle | Pendência |
|---|---|---|
| modelo escolhe leitura errada | seleção direta 8/16 no adicional; C usa regras e duas seleções restritas | manter geração no harness, nova avaliação ampla e independente |
| resultado positivo em conjunto pequeno | adicional 24 casos, dois com LLM híbrido, todos escritos pelo executor | não inferir generalização, probabilidade calibrada ou segurança de produção |
| fonte irrelevante ou não recuperada | texto aprovado não prova relevância; T05 histórico sem fonte | revisão editorial/linguística e avaliação independente, sem relaxar limiar por rótulo |
| esclarecimentos excessivos | B responde dez de 24, C doze; negações conservadoras e filtros limitados | ampliar cobertura com testes reservados, sem assumir pedidos ambíguos |
| pressão de memória | fotografias do sistema 88–92% em C; modelo Q8/8192 mantido | janela 2048 manual e nova medição; Q4 só após autorização, sem download nesta fase |
| timeout deixa servidor ocupado | prazo de 10 s e sequência interrompida após timeout | não é isolamento rígido de CPU nem cancelamento comprovado do servidor |
| emergência não detectada | protocolos e canais existentes preservados, tarefa humana honesta | revisão independente; detector não é triagem nem garantia, fila não contínua |
| manipulação não reconhecida | filtros, catálogo, schemas, executor e ausência de escrita | testes sintéticos não eliminam todas as injeções |
| privacidade/produção | apenas dados sintéticos, logs sem conteúdo/identidade, gates bloqueados | DPO, retenção/base legal, cifra, identidade institucional, operação e monitoramento |
| métricas incomparáveis | escopos, origem, fixtures e denominadores identificados | não atribuir ganho intrínseco ao LLM; TTFT/CPU/GPU/pico não medidos |
| portabilidade e acessibilidade | Windows/Python 3.13/Edge desktop e 375 px | Linux/CI/Docker, dispositivo real, usuários e avaliação oficial HL7 não executados |
| contratos legados | 54 operações preservadas, novo campo gerencial opcional | AU-18 e demais pendências anteriores continuam |
| uso paralelo durante a conferência de hashes | 11/12 hashes iguais; login/worker convencional às 14:30–14:31, banco íntegro, investigação somente leitura; uso paralelo confirmado pelo usuário, pendência esclarecida | conservar alterações do usuário; uso contínuo impede exigir hash imutável do banco; não sobrescrever nem afirmar igualdade com a baseline |

Gate C permanece pendente. Não há homologação SUS, produção, escrita autônoma, agente ou MCP liberado. A Fase 05 permanece planejamento.
