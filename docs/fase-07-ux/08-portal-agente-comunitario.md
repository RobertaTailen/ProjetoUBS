# Portal do agente comunitário de saúde

**Problema:** lista corrida de faltas (24 linhas na microárea do perfil de teste; 3.740 px de altura no celular), sem priorização.

| Melhoria | Efeito |
|---|---|
| Faltas **agrupadas por paciente** dentro de cada região recolhível: nome, telefone parcialmente oculto, nº de faltas, datas e atendimentos | 24 faltas viram 7 pacientes (3.740 → 2.216 px no celular) |
| Quem mais faltou aparece primeiro; **3 ou mais faltas** recebem o selo "acompanhar" | Define quem procurar |
| Resumo ("24 faltas em 1 região") e período ajustável | Planejar o dia |
| Sem menu quando há uma só tela; botões de 44 px; sem rolagem horizontal | Celular |

Privacidade preservada: o backend continua entregando só as microáreas vinculadas ao login e com telefone mascarado; a API nega ao ACS tarefas, indicadores, pacientes e lista de espera (`403` verificado no navegador).

**Lacunas de negócio (não implementadas por exigirem backend novo):** pacientes vinculados, consultas próximas, confirmações pendentes, tarefas e registro de ações do ACS → Fase 08.
