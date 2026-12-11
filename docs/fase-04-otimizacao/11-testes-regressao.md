# Testes, contratos e rastreabilidade

Baseline: 658 aprovados. Novos testes em `test_routing.py`, `test_routing_integracao.py` e `test_routing_avaliacao.py`. Verificação focada com arquitetura: 129 aprovados. Nenhum teste anterior foi removido ou teve asserção relaxada.

| Requisito / regra | Critério de aceite | Verificação |
|---|---|---|
| RF-H-01 router / RN-21 | emergência e segurança antes de leituras, ambiguidade preserva estado | `test_routing.py`, emergência/negação/permissões |
| RF-H-02 parâmetros / RN-22 | datas relativas usam referência/fuso, filtros não representados pedem esclarecimento | parâmetros, virada de ano, bissexto, manhã/amanhã, turno/tipo/período inválido |
| RF-H-03 resposta determinística | resultados tipados, fontes/cartões, sem geração de apresentação | sete leituras, estado vazio, conhecimento sem fonte e documento manipulado |
| RF-H-04 estratégia híbrida / RN-23 | candidatos por domínio/perfil; JSON não autoriza ação | seletor compacto, campos extras, repetidos, nome inventado, escrita e expansão de catálogo recusadas |
| RF-H-05 observabilidade / RN-24 | agregados reais por mecanismo/origem, sem mensagem ou identidade | métricas concorrentes, P95 delimitado, auditoria mínima e navegador |
| RF-H-06 avaliação | rótulo não altera saída, corpus externo estrito e hash | `test_routing_avaliacao.py`, denominadores, recusa não vira acerto |
| RNF-H-01 ativação local | desligado por padrão, DEMO obrigatório, sem geração no aplicativo | configuração inválida, demonstração desligada, teste falha se criar provedor |
| RNF-H-02 permissões e integridade | mesmas sete ferramentas, leitura query_only, vínculo do login e auditoria obrigatória | fotografia do domínio, isolamento, tentativa UPDATE e trigger de auditoria |
| RNF-H-03 orçamento | sem fila infinita, uma geração, prazo total, interrupção por memória/timeout | semáforo, provedor compartilhado anterior, pressão e interrupção de sequência |
| RNF-H-04 compatibilidade | 54 operações, FHIR e rotas anteriores preservados | regressão completa e comparação OpenAPI |
| RNF-H-05 desempenho | metas de 2 s determinístico e 10 s LLM medidas sem mistura de escopos | HTTP/SQLite 35 chamadas e comparações reais A/B/C |

Navegador: **77/77 com router desligado**, **91/91 ativo**, desktop e 375 px, nenhuma exceção JavaScript. Inclui portais, sete leituras, fontes, cartões/vazio, teclado, permissões, emergência e painel. As respostas HTTP 401 (senha incorreta), 409 (cadastro duplicado) e 404 (link inexistente) são esperadas. Capturas em `evidencias/telas-desligado/` e `evidencias/telas-router/`.

Ocorrências preservadas: um teste novo detectou orientação indevida do classificador para pergunta sem contexto; o router agora exige contexto administrativo compatível para essa estratégia. Outro teste novo foi adequado ao campo de cartões opcional da rota legada. A primeira execução completa final parou antes de executar testes porque pytest tentou ler logs UTF-16 do PowerShell como doctest UTF-8. Os logs foram convertidos, preservando conteúdo; não foi alterada a coleta ou removido teste. Saída em `suite-final-coleta-falhou.txt` e conversões em `normalizacao-evidencias.json`.

Suíte completa final: **790 aprovados**, 12 avisos, **878,88 s**, preservando os **658 anteriores e acrescentando 132**. Cobertura `app/`: **97,371% (2963/3043)**, acima dos 97,115% da nova baseline; total `app/` + `ml/`: **87,889% (3222/3666)**. Nenhum módulo novo foi omitido. Testes convencionais não exigem LM Studio. Navegador, inferência e suíte completa foram separados; toda a persistência de ensaios usa bancos temporários.

Revisão final: a suíte em andamento foi interrompida para recusar filtros de atendimento/turno/situação que os contratos de leituras próprias não representam. Acrescentados sete casos e dois replays do bruto real A/C, sem novas gerações: **138 testes focados aprovados**. Os replays conservaram seleções, códigos e ferramentas executadas. A execução interrompida está em `suite-interrompida-revisao-filtros.txt`; a nova suíte completa usa o código congelado em `bae6973`.

A revisão automática da plataforma recusou iniciar a avaliação histórica enquanto considerava a sessão anterior ativa. Após confirmar encerramento com código zero e ausência de processos Python remanescentes, a nova execução sequencial foi permitida. O comando recusado não gerou inferência; nenhum controle foi contornado.

Conferência de preservação posterior: 11/12 hashes iguais. `agendaubs_v2.db` mudou às 14:31, com login às 14:30 e execução convencional de lembretes às 14:31. O diagnóstico somente leitura confirmou integridade e nenhuma alteração de bytes pela investigação. Os roteiros desta fase apontam explicitamente para arquivos temporários; a suíte não referencia esse nome nem executa `iniciar_windows.bat`. Após a entrega técnica, o usuário confirmou: “Sim, usei o aplicativo ou alterei o banco”. A confirmação esclarece a pendência de uso paralelo, sem atribuir cada alteração individual. O banco atual não foi substituído por backup nem regravado. A conferência original de hashes permanece registrada; o relatório não declara preservação byte a byte desse arquivo. Esta atualização documental não altera código ou resultados dos testes. [Registro da confirmação](evidencias/confirmacao-uso-paralelo.json).
