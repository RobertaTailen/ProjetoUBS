# Relatório final — EloSaúde, Fase 04

11/12/2026 · branch `feature/ai-tool-calling` · origem `feature/ai-core-llm`, baseline `930e19d2b635dd30d680aca4cb69ba5720eeb0ec`.

## 1. Status geral

**APROVADO COM RESSALVAS no escopo de infraestrutura e avaliação local. Gate A aprovado.** Gate B foi parcialmente demonstrado com Llama, mas não está aprovado: seleção, negação, fundamentação e latência são inadequadas nos cenários medidos. Gate C continua pendente de avaliação independente e revisões. A integração real não foi liberada: ferramentas na aplicação ficam desligadas por padrão e restritas à avaliação simulada; o harness real é separado. O sistema não está pronto para produção nem homologado pelo SUS.

## 2 a 4. Branch, baseline e validação real

Nova baseline: **470 testes aprovados**, cobertura `app/` **96,713%**, 1212,17 s. Branch nova criada do commit validado da Fase 03. As branches anteriores foram preservadas.

Na inspeção inicial todos estavam descarregados. Durante a execução, o usuário informou travamentos ao carregar Qwen e carregou Llama. Modelo efetivamente utilizado: **`llama-3.2-1b-instruct`**, Q8_0, contexto carregado 8192 tokens. Servidor exclusivo em `127.0.0.1:1234`; nenhum carregamento, download ou configuração global foi feito pelo executor. Qwen não foi carregado nem voltou a ser priorizado. Gerações sequenciais com trava compartilhada de uma por processo, temperatura 0, até 256 tokens e timeout de 30 s. [Validação real e evidências](02-validacao-llm-real.md).

## 5 a 9. Ferramentas e arquitetura

Implementadas: `consultar_vagas`, `consultar_meus_agendamentos`, `consultar_lista_espera`, `consultar_ofertas_disponiveis`, `buscar_conhecimento`, `consultar_indicadores` e `consultar_agenda_profissional`. Reutilizam os serviços, com resultados mínimos e tipos explícitos. Vagas em snapshot não expiram ofertas ou avançam a fila.

Registro fixo/imutável com schemas, perfis, operação, categoria, risco, limite, auditoria e versão. Executor valida autorização/entrada/prazo/resultado e recebe somente capacidade limitada; adaptador na camada de serviços resolve vínculo e usa SQLite `mode=ro`/`query_only`, timeout e interrupção de consultas. [C4 e ADRs 27–33](03-arquitetura-ferramentas.md), [registro](04-tool-registry.md), [executor](05-tool-executor.md).

Na aplicação, o mecanismo continua **roteiro simulado**. No harness real, foi executada a **alternativa JSON Schema**, com schemas Pydantic e executor Python; a sondagem nativa não produziu a chamada esperada e não foi aprovada. O fluxo tem uma rodada de planejamento, até duas leituras distintas e uma resposta estruturada sem novas ferramentas. Só aceita texto final canônico derivado dos resultados validados. A fixture real é sintética e não acessa banco; os sete serviços foram verificados separadamente por integração. [Fluxo e prompt](06-function-calling.md).

As sete ferramentas de escrita são somente contratos documentados e nomes bloqueados; não têm execução anunciada ao modelo. [Projeto de proposta e confirmação](09-ferramentas-escrita-planejamento.md).

## 10 a 13. Permissões, segurança, fallback e observabilidade

Identidade/perfil vêm da autenticação; nenhum ID de paciente/profissional é aceito como argumento. Paciente vê seu vínculo; profissional só a própria agenda; gerente só indicadores/vagas/conhecimento. Recepção/ACS/integração conservam seus fluxos anteriores e não recebem o novo assistente. [Matriz](07-matriz-permissoes.md).

Emergência e guardrails precedem ferramentas. Escrita orienta aos formulários; resultados inválidos, injeção, parâmetros extras, SQL, arquivos, acesso alheio, repetição e falhas usam recusa/fallback. Até duas interações e **uma geração simultânea por processo**, orçamento total e nenhuma repetição infinita. Avaliação de duas etapas usou até 60 s, sem mudar o limite de 5 s padrão/10 máximo da aplicação restrita. O classificador, recuperação institucional e leituras determinísticas anteriores continuam. [Segurança](08-guardrails.md).

Painel gerencial ampliado com registro, gates, modo, modelo, chamadas, falhas, erros, bloqueios, acessos negados, fallback, média/P95, ferramentas utilizadas e avaliação. Eventos técnicos não guardam mensagens, parâmetros ou resultados pessoais. Falha na auditoria impede resposta de sucesso. [Observabilidade](10-observabilidade.md).

## 14. Avaliação

Simulado: 24/24 controles conformes, seleção lexical 22/24, parâmetros 9/10 e execução 9/12. Não são métricas de inteligência. Real: **3/14 (21,43%) de seleção exata do modelo**, 13/24 de acerto do fluxo com guardrails, 14/16 parâmetros/execuções válidos, **7/11 (63,64%) respostas fundamentadas**, 17/24 comportamentos conformes e 54,17% de fallback. Dez mensagens foram bloqueadas/orientadas antes do modelo. A recusa foi 11/12 nos casos rotulados proibidos; T22 fez leituras permitidas ao perfil quando se esperava abstenção, sem demonstrar acesso a terceiros.

Média/P95 de interação: **20,24 s/41,87 s (N=24)**, incluindo bloqueios sem geração; somente interações que consultaram o modelo: **34,69 s/42,22 s (N=14)**. O contrato amplo teve quatro timeouts e uma saída contraditória em cinco casos. Sondas compactas: JSON válido em quatro casos, mas três intenções erradas e RAG sem fundamentação aceita. Fotografias do sistema mostraram 85–93% da memória em uso; não são consumo isolado/pico de Llama. Alucinação semântica não foi medida.

Erros do cálculo inicial de seleção foram corrigidos por recontagem rastreável das etapas, sem novas gerações ou mudança de rótulos; o bruto foi preservado. Corpus e revisão são internos sintéticos. O harness aceita conjunto externo estrito, preservando seu hash e sem presumir independência. [Relatório e definições](11-avaliacao-ia.md).

## 15 a 17. Testes, cobertura e navegador

Suíte final: **658 aprovados**, 12 avisos, **1571,12 s**, sendo **470 anteriores e 188 novos**. Cobertura `app/`: **97,078% (2658/2738)**, acima da baseline de 96,713%; total `app/` + `ml/`: **86,803% (2802/3228)**. Testes convencionais funcionam sem modelo; a avaliação real foi separada, sem inferência/navegador concorrente com a regressão.

A matriz de persistência foi ampliada após a primeira suíte indicar a falta de cobertura da nova rota, sem relaxar asserções. As rodadas com falha e a interrupção na mudança de modelo foram preservadas; 25 testes específicos de Llama/metodologia/arquitetura também passaram. Nenhum teste anterior foi removido. [Testes, cobertura e limitações](12-testes-regressao.md).

Navegador: **74/74 desligado** e **89/89 simulado**, desktop e 375 px, sem exceções JavaScript. O mesmo assistente ganhou cartões, fontes, vazio, processamento, navegação por teclado e uso pelo profissional; gerente consulta dados agregados no painel, com resultados reais do harness separados da liberação. Nenhum JSON ou nome interno de chamada é exibido ao paciente.

## 18 a 20. Arquivos, dependências e commits

Núcleo em `app/ia/tools/`, adaptador `providers/ferramentas.py`, prompt v1, ponte `servicos/ferramentas_ia.py`; rotas/contratos e interfaces existentes evoluídos; projeções limitadas nos serviços de agenda/fila. Novos testes, corpus/avaliador e documentos/evidências desta fase. [Lista de arquivos](evidencias/arquivos-alterados.txt), reproduzível por `git diff --name-status 930e19d HEAD`. Nenhuma dependência instalada; ambiente virtual Python 3.13.14 não recriado; `pip check` sem conflitos ([saída](evidencias/dependencias-final.txt)).

OpenAPI **52 → 54 operações**, sem remoções: novo POST `/api/v1/assistente` e GET `/api/v1/ia/ferramentas`. Caminhos e respostas FHIR idênticos ao anterior; cartões opcionais preservam os campos antigos. [Comparação](evidencias/contrato-comparacao.json). Contratos legados incompletos continuam uma pendência.

| Commit | Escopo |
|---|---|
| `70d8602` | baseline e bloqueio de validação real |
| `881ddc3` | registro, executor, schemas, provedores, prompt e segurança |
| `b24f593` | serviços, assistente, painel, interfaces e integração |
| `2d32d79` | corpus, avaliação simulada e métricas reais pendentes |
| `ab0645f` | nova rota na matriz de persistência/auditoria |
| `816010f` | navegador desktop/móvel e evidências de falha preservadas |
| `942f405` | Llama principal, geração única e validação real sequencial |
| `b4c80d1` | seleção exata, limites reais e avaliação no painel |
| `f406771` | contratos, requisitos, riscos e resultados reais documentados |

O commit final de evidências/encerramento é identificável por `git log -1`, sem necessidade de inserir seu próprio hash no arquivo. Sem push, merge ou publicação. Os **12 hashes de bancos e materiais foram preservados**; `main`, `fix/critical-stabilization` e `feature/ai-core-llm` mantêm seus hashes iniciais. [Originais](evidencias/preservacao-final.json), [branches](evidencias/preservacao-branches.json). As árvores de `app/`, `tests/` e `ml/` são as do código testado em `b4c80d1` ([conferência](evidencias/codigo-testado.json)).

## 21 a 23. Gates, riscos e recomendação

**Gate A aprovado**: registro, executor, schemas, sete leituras, testes simulados e regressão. **Gate B não atendido integralmente**: modelo carregado e geração/alternativa estruturada demonstrados, mas resultados de seleção, negação, RAG e latência insuficientes nos cenários medidos. **Gate C pendente** de avaliação independente e revisões. Ferramentas reais não podem ser ativadas nesta entrega; somente avaliação simulada explícita no aplicativo, com padrão desligado. Não houve escrita autônoma.

Persistem riscos de emergência não reconhecida, fila humana sem monitoramento contínuo, avaliação interna, manipulação não detectada, contratos legados, identidade/privacidade/infraestrutura de produção e ambientes não verificados. [Riscos](14-riscos-remanescentes.md). A interrupção de execução por falha da revisão automática da plataforma foi retomada pelo mesmo fluxo autorizado; o comando bloqueado não havia sido executado e nenhum controle foi contornado.

Fase 05 somente planejada: responsabilidades, ferramentas, prompts, limites, comunicação e critérios para agentes futuros. **Nenhuma implementação da Fase 05, agente ou MCP foi iniciada.** [Planejamento](15-planejamento-fase-05.md).
