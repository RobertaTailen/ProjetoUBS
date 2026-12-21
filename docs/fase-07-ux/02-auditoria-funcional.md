# Auditoria funcional (estado anterior à Fase 07-UX)

Método: aplicação real em loopback com banco sintético descartável; Edge headless; cada perfil percorreu suas jornadas em **desktop (1366×800) e celular (375×812)**; 42 capturas em `evidencias/antes/`, medições em `evidencias/testes/achados-antes.json`, comportamento de ações em `fluxos-antes.json`. Os problemas, priorizados, estão em [03](03-problemas-identificados.md).

**Resultado geral:** nenhum P0. As jornadas essenciais funcionavam, sem exceção de JavaScript e sem rolagem horizontal; o que faltava era clareza, foco e adequação a toque/leitura.

| Perfil / tela | Objetivo | O que já funcionava | Incompleto ou falho | Principais achados |
|---|---|---|---|---|
| **Login** | Entrar | Entrada, redirecionamento por perfil | — | Texto técnico `AGENDAUBS_DEMO=1`; sem mostrar senha; erro duplicado "título: detalhe" |
| **Paciente — portal** | Ver, confirmar, remarcar, cancelar, marcar, lista de espera, oferta, assistente | Todas as ações da API, assistente com fontes | Sem destaque da próxima consulta; sem sugestão de horários; avisos que não somem | P1-01..03, 07; P2-01..04, 13 |
| **Paciente — link do lembrete** | Confirmar/cancelar sem login | Funcionava | Status cru; `confirm()` nativo | P2-01, 08 |
| **Recepção — agenda do dia** | Agendar, presença/falta, cancelar, remarcar | Todas as ações | Paciente em lista suspensa longa; sem resumo; links padrão entre botões | P2-05..08 |
| **Recepção — tarefas** | Fila de contato humano | Prioridade de urgentes, conclusão | Botões pequenos; `Cancelou` sem confirmação | P2-02, 08 |
| **Recepção — lista de espera / pacientes** | Fila, busca, cadastro | Funcionava | Seleção sem busca | P2-05 |
| **Profissional** | Agenda do dia | Lista do dia, assistente | Saudação "Olá, Dra.!"; sem resumo, sem navegação por dia; **não registra comparecimento (restrição da API)** | P1-04, P2-12; lacuna de negócio |
| **ACS** | Busca ativa | Faltosos por região, só microáreas vinculadas | Lista corrida de faltas (24 linhas na microárea de teste); **sem pacientes vinculados, consultas próximas, confirmações pendentes, tarefas ou registro de ações (não existem na API)** | P2-11; lacuna de negócio |
| **Gestor — indicadores** | Decidir | 8 indicadores, faltas por região | 5.950 px de altura; nada sinaliza o que está fora da meta | P1-05, P2-14 |
| **Gestor — IA** | Transparência técnica | Métricas, agentes, MCP | Jargão como aba principal | P1-06 |
| **Gestor — lembretes** | Prévia e resposta simulada | Funcionava | Nome "Lembretes e IA" confuso | P1-06 |
| **Cadastros** | Profissionais e agendas | Funcionava | — | — |

**Acessibilidade e responsividade medidas (antes):** em celular, 245 alvos de toque < 44 px nas 21 telas e 135 textos < 12 px; nenhuma rolagem horizontal; nenhum campo sem rótulo nem botão sem nome; `lang="pt-BR"`, um `h1`, foco visível e `prefers-reduced-motion` já presentes.
