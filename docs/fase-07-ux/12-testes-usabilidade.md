# Testes funcionais e de usabilidade no navegador

`evidencias/scripts/validar_jornadas.py` — Edge headless, servidor em loopback, **banco sintético novo para cada tamanho de tela**, contas fictícias da demonstração. Resultado: **176/176 verificações aprovadas** (88 em celular 375×812 e 88 em desktop 1366×800), **0 exceções de JavaScript e 0 erros HTTP inesperados** (os `401` de senha errada, `403` de permissão e `404` de link inválido são exercícios propositais). Log: `evidencias/testes/jornadas-log.txt`; dados: `jornadas.json`.

| Perfil | O que foi exercitado de ponta a ponta |
|---|---|
| Paciente | Saudação; próxima consulta com dia da semana; confirmar presença (aviso específico, cartão muda, aviso some sozinho); próximos horários por dia; marcar com diálogo de resumo; remarcar com de/para; cancelar (foco em "Não, manter", desistir mantém, confirmar cancela); lista de espera; assistente por sugestão, "mudar meu horário" → remarcação, pedido de atendente → orientação humana, pergunta ininteligível → procurar recepção; nenhum código de status nem termo técnico na tela; alvos ≥ 44 px (celular); sem rolagem horizontal |
| Recepção | Abas do perfil; ausência de link de API; resumo do dia; busca filtrando pacientes (e "nenhum encontrado"); agendar com confirmação; falta pede confirmação; cancelar com contexto; remarcar em diálogo; tarefas; lista de espera |
| Gestor | Abre em Indicadores; 8 indicadores; comparecimento, faltas, vagas reaproveitadas e lista de espera visíveis; sem jargão fora da aba técnica; altura da tela; pergunta ao assistente; períodos rápidos; IA técnica secundária e recolhida; lembretes |
| ACS | Só busca ativa, sem menu; faltas por paciente com "acompanhar"; telefone mascarado; **API nega** tarefas, indicadores, pacientes e fila (403) |
| Profissional | "Olá, Dra. Ana!"; resumo; Hoje/Amanhã/Próximo; sem ações de escrita; **API nega** registrar presença (403); assistente |
| Login e link | Senha errada com mensagem humana; mostrar senha; acesso de demonstração; link do lembrete (confirmar, cancelar com diálogo, estado cancelado); link inválido |

**Persistência e integração:** as ações gravam no banco sintético e a tela relida reflete o resultado (por exemplo, a consulta marcada aparece na lista; o link cancelado passa a "Cancelada").

**Limites desta validação:** automação com dados sintéticos e navegador único (Edge); **não houve teste com pessoas reais**, leitor de tela real, outros navegadores nem dispositivo físico. Os 176 testes verificam comportamento e medidas objetivas; não substituem avaliação de usabilidade com usuários, recomendada para a Fase 10.
