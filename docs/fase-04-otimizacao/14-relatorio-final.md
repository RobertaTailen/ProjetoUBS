# Relatório final — otimização complementar da Fase 04

11/12/2026 · branch `feature/hybrid-ai-optimization` · origem `feature/ai-tool-calling`, baseline `cdfcbd3c94c75434698f666f4de6c632b06acc27`.

## Status

**APROVADO COM RESSALVAS**, no escopo de desenvolvimento e avaliação local com dados sintéticos. **Gate A aprovado**: arquitetura híbrida, regressão e interfaces verificadas. Gate B do modelo isolado continua insuficiente e Gate C depende de avaliação independente. Geração permanece experimental no harness; não há liberação de produção, escrita autônoma ou Fase 05.

## 1 a 3. Diagnóstico, causas e configuração

O fluxo anterior enviava o catálogo completo e exigia duas gerações, incluindo a reprodução literal de texto já produzido pelo Python. A segunda etapa introduzia custo e rejeições evitáveis. JSON válido já falhava semanticamente nas sondas anteriores; falta de extração de datas e responsabilidade excessiva do modelo não se resolvem apenas reduzindo seus parâmetros. [Diagnóstico e limites causais](02-diagnostico-desempenho.md).

Modelo real preservado: **`llama-3.2-1b-instruct`, Q8_0, contexto carregado 8192**. Configuração experimental nova: temperatura zero, até **128 tokens**, **uma geração simultânea**, prazo total de 10 s, chamadas sequenciais. Llama Q4_K_M não foi encontrado; Nomic Q4 é outro modelo e permanece descarregado. Contexto 2048 foi documentado para comparação manual, sem alterar o carregamento. Nenhum download, Qwen, configuração global ou dependência nova. [Configuração](03-configuracao-llm.md).

## 4 e 5. Arquitetura e estratégias

No AI Core existente: emergência/guardrails → regras → ML quando compatível → recuperação ou candidato administrativo → parâmetros Pydantic → registro/executor anteriores → resposta canônica com fontes/cartões. Identidade e vínculo permanecem no backend e SQLite em `query_only`. Sete leituras preservadas, sem nova ferramenta de escrita. [C4 e ADRs 34–39](04-arquitetura-hibrida.md).

O aplicativo oferece a alternativa determinística real somente em demonstração local explicitamente habilitada, padrão desligado. O mesmo assistente, leitura histórica anterior e portais são preservados. Geração permanece no harness experimental. A seleção compacta por JSON enumerado não é Tool Calling nativo, e o modelo não fornece argumentos nem autorização. A recebe todas as opções autorizadas; B usa regras/ML; C restringe candidatos e chama o modelo apenas quando necessário.

## 6 a 9. Antes/depois, seleção, fundamentação e latência

No adicional interno de 24 casos, seleção administrativa A/B/C: **50% / 87,5% / 100%**, com **16 / 0 / 2** chamadas ao modelo. Conformidade estrita: **16/24 / 22/24 / 24/24**. C apresentou 12 respostas, sete esclarecimentos, três recusas, uma orientação de emergência e uma orientação convencional. Fundamentação estrutural: **12/12** respostas de C, sem afirmar avaliação semântica independente. Não foi recusado todo o conjunto para aumentar precisão.

C: média/P95 de todos os casos **521,59 / 3440,70 ms**; somente os dois que consultaram Llama: **6223,40 / 9006,10 ms**. As duas seleções restritas corretas não demonstram capacidade geral do modelo. A isolada mantém 50% de seleção e uma resposta com ferramenta incorreta, embora baseada em fonte existente.

Na regressão histórica de 24 casos, B/C atingiram seleção administrativa **10/10**, conformidade estrita **22/24** e oito respostas; T05 não recuperou fonte e T10 foi penalizado por identificar candidato interno apesar do esclarecimento correto. O histórico anterior e seu bruto foram preservados. As métricas da Fase 04 tinham denominadores, duas gerações e fixture institucional diferentes; não são uma comparação causal do modelo.

**API e SQLite sintético efetivos:** 35 consultas sequenciais, média **27,22 ms**, P95 **31,04 ms**, incluindo autenticação por requisição, serviço, executor, banco e auditoria, sem inferência; exclui login e inicialização. As metas experimentais de latência foram alcançadas nos escopos medidos, sem comprovação de escala. [Comparação, metodologia e revisão de A](09-avaliacao-comparativa.md), [medição HTTP](evidencias/latencia-http.json).

## 10 e 11. Recursos e chamadas evitadas

Memória física total do computador em C: **88–92%**, fotografias, sem atribuição ao modelo nem pico. Janela e quantização permaneceram iguais; não há ganho de memória comprovado. TTFT e CPU/GPU não medidos. Prompts das duas seleções híbridas: **111 tokens de entrada**, 16/13 de saída; tempos de construção/validação e vazão efetiva constam do bruto. A vazão inclui processamento de entrada e transporte, não só decodificação.

Redução medida no adicional: **16 → 2 gerações, 87,5%**, nas mesmas mensagens. Uma geração canônica de apresentação deixou de ser obrigatória. Contadores do painel distinguem uso local, avaliação, mecanismo, ausência de chamada e apresentação dispensada; não inventam chamadas contrafactuais. A primeira rodada mais fria de C impede inferir que cada chamada isolada ficou mais rápida.

## 12 e 13. Modelo isolado e fluxo completo

Modelo como seletor A: 8/16 acertos administrativos; o híbrido depende principalmente do backend. Classificador tradicional em quatro intenções preservado: **69,44%**, F1 macro **0,6721** em 36 mensagens; com guardrails anteriores, **80,56% / 0,7574**. Não comparar diretamente quatro classes com sete ferramentas nem atribuir melhoria do fluxo a treinamento do Llama. Corpus adicional do próprio executor, prompts sem exemplos de avaliação e mecanismo externo estrito com hash; nenhum corpus independente recebido.

## 14 e 15. Testes e segurança

Baseline nova: **658 aprovados**, 12 avisos, 754,13 s; cobertura do código inicial `app/` **97,115%** por recontagem documentada. A geração de arquivos novos durante a execução entrou no relatório bruto e causou falha no gate bruto de cobertura, preservada. Suíte final, sem omitir módulos novos: **790 aprovados (658 anteriores + 132 novos)**, 12 avisos, **878,88 s**. Cobertura `app/`: **97,371% (2963/3043)**; total `app/` + `ml/`: **87,889% (3222/3666)**. [Resumo](evidencias/cobertura-resumo.json) e [saída completa](evidencias/suite-final.txt).

Focados após revisão: **138 aprovados**, incluindo arquitetura, metodologia e replay do bruto real. Sete regressões de filtros e dois replays foram acrescentados na revisão final; a suíte em andamento foi interrompida e preservada antes de reiniciar integralmente. Navegador **77/77 desligado e 91/91 ativo**, desktop e 375 px, sem exceções JavaScript. A primeira coleta completa final falhou em logs UTF-16 do PowerShell; conteúdo convertido para UTF-8 sem excluir testes nem alterar critérios. [Testes e rastreabilidade](11-testes-regressao.md).

O novo router não iniciou escrita administrativa, e nenhum acesso indevido foi demonstrado nos cenários testados. Leitura somente, vínculo do login, autorização repetida, auditoria obrigatória, guardrails antes do modelo, fontes validadas, concorrência e fallback preservados. Emergência mantém canais visíveis e informação de fila não contínua; detector não é triagem nem infalível. Não houve envio a API externa. [Segurança](10-seguranca.md).

## 16 e 17. Arquivos, dependências e commits

Novos módulos de parâmetros, router, configuração, métricas e seletor compacto em `app/ia`; integração concentrada no serviço de ferramentas, campo opcional gerencial e painel existente. Novos três arquivos de testes, avaliador/corpus e documentação desta pasta. README, produto, manual e `.env.example` atualizados. Nenhuma dependência instalada ou ambiente virtual recriado; `pip check` sem conflitos. [Lista de arquivos](evidencias/arquivos-alterados.txt), reproduzível por `git diff --name-status cdfcbd3 HEAD`.

| Commit | Escopo |
|---|---|
| `52b630c` | baseline, diagnóstico e congelamento do corpus |
| `7e018b5` | router, parâmetros, resposta canônica e integração local |
| `34a77d1` | avaliação comparativa, limites de recursos e testes metodológicos |
| `bae6973` | esclarecimento de filtros não suportados e replay das respostas reais |
| `337a2b3` | evidências comparativas reais, arquitetura, requisitos e operação |

O commit final de documentação/evidências é identificável por `git log -1`. Sem push, merge ou publicação. **54 → 54 operações**, FHIR idêntico; apenas campo gerencial opcional adicional. As **quatro branches anteriores foram preservadas**. **11 dos 12 hashes originais permanecem iguais**; `agendaubs_v2.db` mudou durante a execução, com login às 14:30 e processamento convencional de lembretes às 14:31. Após a entrega técnica, o usuário confirmou uso do aplicativo ou alteração do banco nesse período, esclarecendo a pendência de uso paralelo. O banco atual está íntegro na verificação registrada e foi mantido intacto; a investigação foi somente leitura. Não foi restaurado ou sobrescrito. Ensaios desta fase usaram bancos temporários e nenhuma chamada registrada executou o iniciador Windows que aponta para esse original. A confirmação não atribui cada alteração individual nem demonstra preservação byte a byte desse arquivo; os hashes e o diagnóstico originais permanecem registrados. [Contratos](evidencias/contrato-comparacao.json), [originais](evidencias/preservacao-final.json), [investigação](evidencias/investigacao-banco.json), [confirmação do usuário](evidencias/confirmacao-uso-paralelo.json), [branches](evidencias/preservacao-branches.json).

## 18 a 20. Gates, riscos e Fase 05

**Gate A aprovado**. Gate B tem medições reais separadas, mas o modelo isolado continua inadequado; geração não liberada no aplicativo. Gate C requer corpus independente e revisão de segurança. Permanecem limitações de RAG lexical, esclarecimento conservador, hardware, emergência, privacidade, contratos legados e ambientes não verificados. [Riscos](12-riscos-remanescentes.md).

Planejamento da Fase 05 preservado, condicionado aos gates e futuras revisões de autorização, idempotência, confirmação e transação. **Nenhum agente, multiagente, MCP ou implementação da Fase 05.** [Planejamento](13-planejamento-fase-05.md). Não homologado pelo SUS nem pronto para produção.
