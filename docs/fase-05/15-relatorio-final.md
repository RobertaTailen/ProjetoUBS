# Relatório final — EloSaúde, Fase 05

15/12/2026 · branch `feature/ai-agents-orchestration` · origem `feature/hybrid-ai-optimization`, baseline `9cf35f1ebb3e2f06ea1def0613f88e26a6505502`.

## 1. Status geral

**APROVADO COM RESSALVAS**, no escopo de infraestrutura experimental e avaliação local sintética. **Gate A aprovado**: implementação, regressão, contratos e interfaces verificados. Gate B do modelo isolado continua insuficiente; Gate C permanece pendente. Agentes experimentais desligados por padrão, sem geração real no aplicativo, escrita autônoma ou MCP. Sistema não homologado pelo SUS nem pronto para produção.

## 2 a 5. Arquitetura, agentes, orquestrador e colaboração

Três responsabilidades determinísticas no AI Core existente: **agendamento**, **conhecimento** e **gestão**. Registro fixo e imutável informa domínio, responsabilidade, objetivo, perfis, ferramentas, contratos, estratégia, limites, disponibilidade, fallback e versão. Não há instância obrigatória de LLM por agente nem framework novo.

O orquestrador reutiliza o Intelligent Router, guardrails, extração, Tool Registry/Executor e adaptador de serviços. Segurança da mensagem completa precede decomposição; o plano inteiro é autorizado antes de qualquer leitura. Até dois agentes distintos e duas ferramentas distintas, sequenciais, sem ciclos ou repetição, com prazo global e contexto por solicitação. Identidade do backend, parâmetros validados e resultados mínimos não persistem entre usuários. Consolidação canônica preserva fontes/cartões; falta de informação permanece explícita e falha de segurança descarta a resposta parcial. [C4 e ADRs 40–48](02-arquitetura-agentes.md), [colaboração](08-colaboracao-agentes.md).

## 6. Ferramentas e regras

As sete leituras anteriores permanecem: consultar vagas, próprios agendamentos, própria lista de espera, ofertas próprias, conhecimento institucional, indicadores gerenciais e agenda profissional própria. Agendamento não acessa banco diretamente; o adaptador repete autorização/vínculo e usa SQLite `query_only`. Dados gerenciais só para gerente. Escritas orientam aos formulários convencionais.

Consulta própria por data ou próxima consulta só usa recorte de snapshot completo; se truncado, pede que o paciente confira a tela. T05 tem normalização explícita de flexão, com limiar e fontes preservados. Conteúdo sem cobertura do tema é descartado, sem alegar compreensão semântica. Indicadores não expostos pelo contrato são declarados indisponíveis neste resumo, sem inventar previsões ou modificar contratos de ferramentas. [Agendamento](04-agente-agendamento.md), [conhecimento](05-agente-conhecimento.md), [gestão](06-agente-gestao.md).

## 7 e 8. Configuração e modelo real

Ativação explícita: `AGENDAUBS_AI_AGENTS_ENABLED=1` e `AGENDAUBS_DEMO=1`, dados sintéticos e servidor em loopback. Padrão desligado; timeout de 0,1 a 5 s, padrão 5. Agentes têm precedência sobre router/simulador quando habilitados; os modos anteriores permanecem disponíveis.

Modelo local efetivamente sondado: **`llama-3.2-1b-instruct`, Q8_0, contexto carregado 8192**. GET nativo confirmou somente Llama carregado e Nomic descarregado. Nenhum Qwen, download, carregamento múltiplo ou mudança global. No harness: uma seleção JSON compacta por interação, até 128 tokens, temperatura zero, prazo total 10 s, chamadas sequenciais. Não é Tool Calling nativo ou autonomia generativa. [Metadados atuais](evidencias/modelo-local.json).

## 9 e 10. Qualidade e resultados comparativos

Corpus interno de 40 casos, escrito pelo executor e conhecido durante o desenvolvimento. Código da medição final: `b815cdf`. Conclusão integral conforme: **25/40 no router anterior → 40/40 no orquestrado**; agentes **24/24**, ferramentas **18/18**, parâmetros rotulados **8/8**, respostas com fontes estruturais **17/17**, sete colaborações e zero gerações nessa comparação. As demais solicitações recebem esclarecimento, limite, recusa, emergência ou orientação convencional conforme seus rótulos. Fontes estruturais não comprovam relevância semântica independente.

A primeira rodada teve 39/40: fonte existente para assunto ausente. O descarte por cobertura do tema e o modo sem fonte foram corrigidos; ambas as rodadas anteriores foram preservadas, sem mudar rótulos. O resultado final é regressão do autor. Histórico original: **23/24 conclusões estritas**, 24/24 comportamentos conformes, nove respostas; T05 encontra fonte e T10 continua penalizado pelo candidato interno, sem executar leitura. [Comparação, denominadores e limitações](11-avaliacao-multiagente.md).

Benefício observado é a composição de responsabilidades e a declaração de limites, com pequeno custo adicional na fixture. Não há evidência de melhora intrínseca de inteligência do Llama ou de ganho isolado de memória.

## 11. Latência e recursos

Fixture orquestrada sem HTTP/SQLite: média **5,67 ms**, P95 **12,45 ms**, N=40. HTTP/SQLite sintético efetivo: **40 chamadas**, média **37,53 ms**, P95 **111,61 ms**. Consultas simples: **35**, média **38,04 ms**, P95 **112,92 ms**; colaborações: cinco, média **33,98 ms**, P95 **40,36 ms**. Inclui autenticação por requisição, serviço, executor, banco e auditoria; exclui login/inicialização. Não é teste de escala ou comparação causal de aquecimento.

Duas sondas finais com Llama: **2/2 seleções restritas**, média **3690,39 ms**, P95 **3948,94 ms**, N=2. Não demonstram seleção geral entre sete ferramentas. Foram quatro gerações reais no total de duas rodadas durante as revisões; apenas duas compõem a medição final. Fotografia do computador antes das sondas finais: **90% da memória em uso**, sem medir pico ou consumo isolado do modelo. CPU registrada é do processo Python, exclui LM Studio/GPU. [Bruto](evidencias/avaliacao-agentes.json), [HTTP](evidencias/latencia-http.json).

## 12. Segurança e avaliação independente

Emergência e guardrails anteriores preservados, antes de agentes. Tarefas urgentes e canais 192/188 continuam independentes do LLM; a fila não tem monitoramento contínuo e não se promete equipe acionada. Detector não é triagem nem infalível. Registro/executor/capacidade mantêm menor privilégio, validação de entradas/saídas, limites e auditoria obrigatória antes de sucesso. Nenhuma escrita administrativa ou acesso indevido demonstrado nos cenários avaliados.

Avaliação externa exige hash de código congelado e árvore correspondente **antes de ler rótulos**, schemas estritos e hash do arquivo. Rótulos não entram na execução. Nenhum conjunto independente foi disponibilizado; arquivo externo, por si só, não comprova independência. **Gate C pendente.** [Contexto e segurança](09-contexto-e-seguranca.md).

## 13 e 14. Testes e cobertura

Baseline: **790 aprovados**, 12 avisos, **989,57 s**, cobertura `app/` **97,371015% (2963/3043)**. Última rodada focada: **125 aprovados** em 31,55 s. Suíte completa final: **909 aprovados (790 anteriores + 119 novos)**, 12 avisos, **889,65 s**, sem inferência/navegador simultâneos. Cobertura `app/`: **97,521143% (3344/3429)**, acima da baseline; total `app/` + `ml/`: **89,127325% (3738/4194)**. Nenhum módulo novo foi omitido, teste anterior removido ou asserção anterior relaxada. Árvores de código são as do commit `946b9a9`. [Saída completa](evidencias/suite-final.txt), [cobertura](evidencias/cobertura-resumo.json), [requisitos, critérios e rastreabilidade](12-testes-regressao.md).

## 15 e 16. Interface e observabilidade

Mesmo assistente, sem escolha manual de agente ou detalhes técnicos para paciente. Painel exclusivo do gerente: registro, ativação, responsabilidades, ferramentas, solicitações, média/P95, falhas/fallback, bloqueios, encaminhamentos, colaborações, chamadas e estratégias por origem. Percurso visual da última interação contém somente etapas/códigos técnicos. Avaliação estática e tráfego efetivo são separados; amostra ausente permanece null.

Edge headless: **81/81 desligado**, **103/103 habilitado**, desktop e 375 px, nenhuma exceção JavaScript. HTTP 401/409/404 provocados pelo roteiro são esperados. [Painel móvel](evidencias/telas-agentes/21-agentes-mobile.png), [colaboração](evidencias/telas-agentes/20-colaboracao-mobile.png), [observabilidade e escopos](10-observabilidade.md).

## 17. Contratos, arquivos e dependências

Novos pacotes `app/ia/agents/` e `app/ia/orchestration/`, integração no serviço anterior, campo gerencial opcional e painel existente. Três novos arquivos de testes; avaliador/resumo sintético em `ml/`; documentação/evidências nesta pasta. README, produto, manual e `.env.example` atualizados. [Lista de arquivos](evidencias/arquivos-alterados.txt), reproduzível por `git diff --name-status 9cf35f1 HEAD`. **54 → 54 operações REST**, nenhuma removida ou acrescentada; caminhos e respostas FHIR **idênticos**. Somente o campo opcional `agentes` foi acrescentado ao painel, com seus campos obrigatórios preservados. [Comparação](evidencias/contrato-comparacao.json).

Nenhuma dependência instalada, modelo baixado ou ambiente virtual recriado. Leitura do SRS reutilizou pypdf já presente na pasta temporária da fase anterior, sem alterar o ambiente. `pip check`: sem conflitos. Materiais das aulas e originais não são redistribuídos.

## 18. Commits locais

| Commit | Escopo |
|---|---|
| `2e4b0b6` | plano, preservação inicial e corpus interno v1 |
| `b5c3b70` | agentes, contexto, orquestração, integração, painel e testes |
| `b9c9d64` | descarte de recuperação sem tema coberto e rótulos móveis |
| `b815cdf` | orientação sem fonte identificada corretamente |
| `946b9a9` | avaliações, corpus v2 anotado e resumo gerencial |

Commit final de documentação identificável por `git log -1`. Sem push, merge ou publicação. As cinco branches anteriores mantêm seus hashes iniciais. [Conferência](evidencias/preservacao-branches.json). As árvores `app/`, `tests/`, `ml/` correspondem ao código testado em `946b9a9`, sem alterações de fonte após a suíte. [Correspondência](evidencias/codigo-testado.json).

## 19. Integridade dos bancos e ocorrências

Ensaios com bancos temporários, sem executar iniciador convencional. Exceção registrada: um teste novo usou restauração ampla de monkeypatch, removeu a configuração temporária e abriu `agendaubs.db` vazio (**0 bytes**) antes de falhar por tabela ausente. Corrigido com escopo restrito; os **12 hashes originais continuavam iguais** na conferência imediata. O arquivo vazio foi mantido, sem exclusão, restauração ou sobrescrita. Log com falha e fragmentos de tokens sintéticos omitidos está preservado. [Ocorrência e hashes](evidencias/ocorrencia-fixture-banco.json).

A preservação compara o estado atual do início desta fase, respeitando as alterações por uso paralelo confirmadas na fase anterior. Conferência após a suíte: **12/12 hashes originais iguais**; arquivo padrão novo continua vazio e sem nova alteração. Nenhum banco foi excluído, restaurado ou sobrescrito. [Preservação final](evidencias/preservacao-final.json).

## 20 e 21. Gates, riscos e recomendação

**Gate A aprovado**. Fluxo determinístico atingiu metas nos casos internos; **Gate B do modelo não é aprovado** por duas sondas restritas. **Gate C pendente** de avaliação independente e revisão de segurança. Fontes lexicais, decomposição conservadora, snapshots truncados, emergência, contexto operacional, privacidade/identidade institucional, contratos legados e ambientes não verificados continuam limitando o MVP. Docker/CI/Linux, HL7 oficial, testes com usuários e auditoria independente não executados. [Riscos](13-riscos-remanescentes.md).

Fase 06 **somente planejada**: MCP reutilizando registro/executor, identidade e autorização, transporte local, contratos, segurança, observabilidade e avaliação. Nenhum MCP, ferramenta autônoma de escrita ou implementação da Fase 06 foi iniciada. [Planejamento](14-planejamento-fase-06.md).
