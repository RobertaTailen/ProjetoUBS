# Planejamento da Fase 08 (não iniciada)

**Fase 08 — Inteligência operacional, previsão de faltas e reaproveitamento de vagas.** Depende de autorização para começar; nada abaixo foi implementado.

Cada item responde às cinco perguntas do redirecionamento (problema, perfil, atividade mais simples, benefício demonstrável, necessidade):

| Item | Problema | Perfil | Benefício demonstrável |
|---|---|---|---|
| Previsão de risco de falta por consulta (modelo simples e explicável sobre histórico sintético: dia, antecedência, confirmação, faltas anteriores) | Faltas desperdiçam vagas | Recepção, ACS | Lista "consultas com maior risco hoje/amanhã" para ligar primeiro; taxa de acerto medida em dados sintéticos separados |
| Reaproveitamento proativo de vagas (sugerir a quem oferecer uma vaga liberada, usando fila e risco) | Vaga liberada vira vaga vazia | Recepção, paciente | Vagas reaproveitadas ÷ liberadas (indicador que já existe) |
| Registro de comparecimento pelo profissional (decisão de permissão) | Recepção é gargalo no registro | Profissional | Tempo de registro; exige decisão RBAC explícita |
| Painel do ACS: pacientes vinculados, consultas próximas, confirmações pendentes, tarefas e registro de ações | O ACS só vê faltas passadas | ACS | Contatos feitos ÷ pacientes em risco |
| Confirmação em lote / "ligar primeiro" na agenda | Ligar para 30 pacientes sem ordem | Recepção | Confirmações obtidas por ligação |

Restrições mantidas: dados sintéticos, sem escrita autônoma da IA, sem novos agentes, sem RAG avançado. Pré-requisito sugerido: validar com usuários reais (Fase 10) quais telas desta fase mais ajudam.

## Backlog de interface e de negócio levantado nesta fase

| Prioridade | Item | Fase |
|---|---|---|
| P3 | Semente da demonstração com horários de madrugada (02:10, 03:10); usar horário comercial | 08 |
| P3 | Ícones SVG próprios no lugar de emojis nos atalhos; modo de alto contraste/fonte maior escolhida pelo usuário | 10 |
| Negócio | Indicadores de cancelamentos totais, vagas disponíveis e tamanho da fila (a API não os entrega hoje) | 09 |
| Negócio | Simulador de impacto (redução de faltas × vagas recuperadas) | 09 |
| Qualidade | Teste de usabilidade moderado com idosos, recepção e ACS; leitor de tela real; outros navegadores | 10 |
| Qualidade | Teste automatizado de interface incorporado à suíte (hoje roda por script manual) | 10 |
| Adiado | Atendimento por voz (opcional); RAG avançado, embeddings, ontologia, memória contextual (arquivados) | sem prazo |
