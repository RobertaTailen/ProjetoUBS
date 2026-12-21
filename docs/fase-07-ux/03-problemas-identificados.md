# Problemas identificados (auditoria no navegador)

Evidências: `evidencias/antes/*.png` (42 telas, desktop 1366×800 e celular 375×812), `evidencias/testes/achados-antes.json` (medições) e `evidencias/testes/fluxos-antes.json` (comportamento de ações). Banco sintético descartável, Edge headless.

Observação metodológica: nas capturas de página inteira, o cabeçalho fixo aparece no meio da imagem; é artefato da captura, não defeito da tela.

**P0 (impede o uso): nenhum encontrado.** Os cinco perfis entram, navegam e executam as jornadas essenciais; 0 exceções de JavaScript, 0 erros HTTP inesperados (o único 401 é a senha errada proposital); nenhuma rolagem horizontal em 375 px.

## P1 — compromete uma jornada essencial

| ID | Perfil | Problema | Evidência |
|---|---|---|---|
| P1-01 | Paciente | Home não destaca a próxima consulta nem a ação principal: consultas futuras e passadas na mesma lista, em ordem cronológica inversa; "Confirmar/Remarcar/Cancelar" só na primeira linha futura, sem contexto | `paciente-inicio-*` |
| P1-02 | Paciente | Aviso de resultado (`#notice`) fixo no rodapé **nunca some** e não diferencia sucesso de erro; mensagens vagas ("Consulta atualizada.", "Entrada registrada.") não dizem o que mudou | `fluxos-antes.json` |
| P1-03 | Paciente | Agendar exige escolher tipo, **dia** e só então ver horários; sem sugestão de próximos dias com vaga; "Sem vagas" obriga a tentar dia a dia | `paciente-buscar-horarios-*` |
| P1-04 | Profissional | Saudação "Olá, **Dra.**!" (usa a primeira palavra do nome) | `profissional-inicio-*` |
| P1-05 | Gestor | Painel com ~5.950 px de altura: 108 faltas listadas em quatro tabelas antes de qualquer resumo; indicadores sem destaque do que exige atenção | `gerente-painel-*` |
| P1-06 | Gestor | A aba "Inteligência Artificial" despeja jargão de arquitetura (AI Core, gates, MCP, agentes, prompts versionados, P95) como aba principal; "Lembretes e IA" mistura prévia de lembretes com IA | `gerente-inteligencia-*` |
| P1-07 | Paciente | Assistente: "quero mudar meu horário de segunda" respondeu sobre lista de espera em vez de remarcação; sem orientação quando não compreende; só 3 sugestões, nenhuma sobre remarcar/documentos/falar com a recepção | `paciente-assistente-pergunta-livre-*` |

## P2 — prejudica a experiência

| ID | Perfil | Problema |
|---|---|---|
| P2-01 | Todos | Status em código bruto e caixa alta (AGENDADA, COMPARECEU…) em todas as telas |
| P2-02 | Todos | Alvos de toque < 44 px: 6 a 24 por tela (botões `pequeno` de 32 px, abas, links "link do paciente") — crítico para idosos e celular |
| P2-03 | Todos | Textos de 11 px (cabeçalhos de tabela, selos): 8 a 35 por tela |
| P2-04 | Todos | Faixa de emergência de 3–4 linhas no topo do celular empurra o conteúdo; |
| P2-05 | Recepção | Seleção de paciente em lista suspensa com ~30 a 200 nomes e CNS, sem busca |
| P2-06 | Recepção | Sem resumo do dia ("quantas consultas, quantas sem confirmação, quantas tarefas") — a pendência só aparece como linha amarela |
| P2-07 | Recepção | "link do paciente" com estilo de link padrão (azul) entre botões; ações da linha misturam cinco comandos com o mesmo peso |
| P2-08 | Recepção/Gestor | Cancelar/aceitar usam `confirm()` nativo, sem texto contextual (quem, quando) e visualmente inconsistente |
| P2-09 | Todos (admin) | Abas cortadas no celular (rolagem lateral escondida: "Pa…"); link "API (OpenAPI)" visível para recepção/ACS |
| P2-10 | Login | Texto técnico "AGENDAUBS_DEMO=1" e senhas em linha corrida; sem alternar visibilidade da senha; erro "Login ou senha inválidos: …" duplica título e detalhe |
| P2-11 | ACS | Lista de faltosos corrida (3.740 px no celular), sem agrupamento recolhível nem resumo por região |
| P2-12 | Profissional | Agenda sem resumo do dia, sem atalhos Hoje/Amanhã/anterior/próximo, status cru |
| P2-13 | Paciente | Seção "Lista de espera" remete a "formulário acima" (confuso) e usa o seletor da seção de agendar |
| P2-14 | Gestor | KPI "Respostas resolvidas pela IA" e metas sem contexto no mesmo nível de indicadores de negócio |

## P3 — melhoria visual ou conveniência

- P3-01 Dados sintéticos com consultas às 02:10/03:10 (semeadura relativa a "agora"); afeta só a demonstração.
- P3-02 Falta de ícones nos atalhos e nos estados vazios.
- P3-03 Mesma taxa de absenteísmo (33,3%) para os três profissionais na semente (dado sintético, não bug).

## Lacunas de negócio (não são defeitos de interface; ficam para as fases indicadas)

| Lacuna | Motivo | Fase |
|---|---|---|
| Profissional não registra comparecimento/falta | A API restringe a escrita a recepção e gerente (RBAC proposital) | Decisão de produto na Fase 08/10 |
| ACS vê só faltosos; sem pacientes vinculados, consultas próximas, confirmações pendentes, tarefas | Não há endpoints para isso; criar exige backend e modelo de vínculo ACS–paciente | Fase 08 |
| Sem previsão de faltas nem reaproveitamento proativo de vagas | Escopo declarado da Fase 08 | 08 |
| Sem simulador de impacto/tendências | Escopo da Fase 09 | 09 |
| Sem horários/telefone institucionais reais | Dados reais não são usados; o assistente já orienta a confirmar com a UBS | — |
