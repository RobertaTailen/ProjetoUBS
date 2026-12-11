# Extração estruturada de parâmetros

`parametros.py` recebe texto, ferramenta e relógio. `America/Sao_Paulo` é explícito; relógio legado sem fuso é interpretado nesse fuso, e relógio com fuso é convertido antes de determinar o dia. Não depende da data do computador para resolver mensagens de avaliação.

Datas ISO, hoje, amanhã, próxima semana (segunda a domingo seguintes), próximo mês e próximo dia da semana são suportados. Dia da semana sem “próxima” pede esclarecimento. Duas datas ISO formam intervalo ordenado. Datas inválidas, referências contraditórias ou mistura de relativas e ISO não ganham valores presumidos.

Vagas: médico/clínica geral, enfermagem, dentista/odontologia; turno manhã, tarde ou todos. “Amanhã” não implica turno manhã. Até sete dias; consultas passadas recusadas. Indicadores: até 31 dias, incluindo mês atual até a referência ou próximo mês completo. Agenda profissional: um único dia.

Histórico próprio admite futuras/histórico. Situações específicas, como confirmadas, e filtros temporais de consultas/fila/ofertas não são silenciosamente ignorados: o usuário é orientado a esclarecer ou usar a tela correspondente. Tipos especializados e turno noturno não recebem equivalente inventado. Todos os parâmetros passam pelos mesmos modelos Pydantic do registro e novamente pelo executor.
