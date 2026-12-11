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

Resultado da regressão completa e cobertura final serão registrados após seu encerramento. Testes convencionais não exigem LM Studio. Navegador, inferência e suíte completa foram separados; toda a persistência de ensaios usa bancos temporários.

Revisão final: a suíte em andamento foi interrompida para recusar filtros de atendimento/turno/situação que os contratos de leituras próprias não representam. Acrescentados sete casos e dois replays do bruto real A/C, sem novas gerações: **138 testes focados aprovados**. Os replays conservaram seleções, códigos e ferramentas executadas. A execução interrompida está em `suite-interrompida-revisao-filtros.txt`; a nova suíte completa usa o código congelado em `bae6973`.
