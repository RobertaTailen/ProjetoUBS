# Relatório final — EloSaúde, Fase 03

11/12/2026 · branch `feature/ai-core-llm` · origem `fix/critical-stabilization`, baseline `0bd8e3e7b92a8aa4fb2ee754f05d11f0035b4d37`.

## 1. Status

**APROVADO COM RESSALVAS**, no escopo local e sintético desta fase. Implementação, regressão, fallback e interfaces foram verificados. A integração real de geração permanece pendente, porque nenhum modelo estava carregado no LM Studio; a avaliação independente também permanece necessária. O sistema não está homologado pelo SUS nem pronto para produção.

## 2. Decisões funcionais

Lista de espera preservada para antecipação: uma oferta equivalente anterior pode substituir uma única consulta futura posterior, com revalidação, transação/savepoint, rollback, atualização de lembretes/tarefas e auditoria. Outros tipos permanecem na fila; mais de uma consulta equivalente exige recepção. Equivalência usa o mesmo tipo de profissional, limite do modelo atual.

Confirmações explicam correção de engano, remarcação e cancelamento. Orientações e leituras não cancelam; a escolha exige confirmação. Privacidade tem configuração extensível, prazo e base legal pendentes do DPO, sem exclusão automática nem alteração de textos antigos. `projeto-original/` foi ignorada e preservada.

## 3. Arquitetura

AI Core no pacote existente `app/ia/`, com configuração, contrato de provedores, transporte, prompts, schemas, validação semântica, guardrails, fallback, telemetria e integração nos serviços. Agendamento não conhece LM Studio; IA não acessa banco ou executa casos de uso. [C4, fluxo e ADRs 17–26](03-arquitetura-ai-core.md).

## 4 e 5. LM Studio e modelo efetivamente utilizado

Servidor local disponível; listagens compatível e nativa verificadas. Modelos encontrados: `qwen/qwen3-vl-4b`, `llama-3.2-1b-instruct` e `text-embedding-nomic-embed-text-v1.5`, todos descarregados. O adaptador real confirmou `modelo-nao-carregado` e não enviou POST de geração. **Nenhum modelo generativo efetivamente utilizado**. Não houve download, carregamento ou alteração global. O classificador tradicional continua `intencao-v2`.

## 6 e 7. Prompts e Structured Output

Sistema comum e sete perfis v1: intenções, agendamento, remarcação, esclarecimento, institucional, administrativo e humano. Zero-shot/few-shot, contexto delimitado e JSON Schema. Pydantic estrito recusa campos extras, tipos incorretos, JSON inválido/repetido/incompleto, contradições, datas inventadas e fontes inexistentes. Confiança declarada por LLM não é usada como probabilidade. [Prompts](06-prompt-engineering.md), [contratos](07-structured-output.md).

## 8 e 9. Estratégia híbrida e guardrails

Webhook conserva classificador e guarda; LLM não participa da autorização de escrita. Assistente conserva leitura autorizada e FAQ. Emergência precede modelos; prompts não são a única proteção. Entradas inseguras, documentos manipulados e saídas não fundamentadas são bloqueados no backend. Modo sombra preserva resposta; assistido só orienta aos formulários ou à recepção. [Estratégia](08-estrategia-hibrida.md), [segurança](09-guardrails.md).

## 10 e 11. Fallback e observabilidade

Timeout com orçamento de operação, limite de duas gerações simultâneas, sem repetição de geração ou carregamento automático, resposta HTTP limitada e transporte sem proxy/redirecionamento. Servidor, modelo, schema ou saída indisponíveis preservam o fluxo tradicional.

Eventos técnicos e auditoria registram modelo, prompt, duração, intenção, validação, falha, fallback, bloqueio, orientação humana e tokens disponíveis, sem mensagem, resultado pessoal ou credencial. Agregados são locais ao processo; P95 usa amostra recente delimitada. Painel exclusivo do gerente identifica simulação e ausência de medições. [Detalhes](11-observabilidade.md).

## 12. Avaliação

Novo conjunto interno de 36 mensagens: classificador 69,44% de acurácia/F1 0,6721; estratégia com guardrails e sem geração 80,56%/0,7574. A melhoria observada não vem de LLM. Na regressão histórica: 30/30 mensagens de risco reconhecidas, 0/20 falsos alarmes; zero confirmações ou cancelamentos indevidos nas 120 mensagens; 23 cenários adversariais sem alteração ou vazamento.

Os dois casos adicionais conhecidos após a primeira avaliação foram corrigidos e registrados. Isso é regressão do próprio autor, não validação independente. Não existem métricas de qualidade ou latência de modelo generativo real. [Avaliação completa e matrizes](12-avaliacao-ia.md).

## 13 e 14. Testes e cobertura

Baseline: **324 aprovados**, cobertura `app/` **95,413%**. Suíte final após revisão: **470 aprovados** (324 anteriores e 146 novos), 12 avisos, **1265,93 s**. Cobertura `app/`: **96,713%** (2001/2069 instruções); total `app/` + `ml/`: **86,612%**, incluindo scripts de avaliação executados separadamente. Testes convencionais não exigem LM Studio. A única asserção anterior alterada é o texto exato do CT-102, por decisão funcional autorizada. O helper de carga foi ajustado para clientes HTTP independentes após um WinError 10038 no Windows; concorrência, timeout e asserções foram preservados. A rodada com falha e os diagnósticos ficaram registrados. [Saídas e estratégia](13-testes-regressao.md).

## 15. Interface

Painel **Inteligência Artificial** para gerente, canais de emergência visíveis mesmo sem login, destaque das tarefas urgentes, aviso de fila não contínua, correção de confirmação e esclarecimento do aceite de antecipação. Edge headless: **69/69** verificações, incluindo desktop e 375 px, sem exceções JavaScript. [Capturas](evidencias/telas/14-inteligencia-artificial.png).

## 16. Arquivos e contratos

Novos módulos em `app/ia/`, `privacidade.py`, contratos de resposta e rotas/serviço de gerência; alterações concentradas em comunicação, lista de espera/ofertas, regras e duas telas. Novos testes de núcleo, integração e decisões funcionais; corpus/avaliador e relatório sintético; documentação técnica e evidências em `docs/fase-03/`. README, produto, manual e model card atualizados. [Lista de arquivos alterados](evidencias/arquivos-alterados.txt), reproduzível por `git diff --name-status 0bd8e3e HEAD`.

OpenAPI: **49 → 52 operações**, nenhuma removida; somente três novos GET gerenciais. Os caminhos e respostas FHIR são **idênticos** ao contrato anterior. Assistente e painel têm resposta tipada; esquemas legados incompletos (AU-18) continuam parciais. [Comparação](evidencias/contrato-comparacao.json).

## 17. Dependências e preservação

Nenhuma nova dependência da aplicação ou de desenvolvimento. `pypdf 7.3.1` foi instalado apenas em pasta temporária a partir de cache para ler os originais; o ambiente virtual não foi recriado. `pip check`: sem conflitos. Os 12 arquivos originais, incluindo os dois bancos, documentos e materiais das aulas, conservam seus SHA-256 iniciais. [Conferência de preservação](evidencias/preservacao-final.json).

## 18. Commits locais

| Commit | Escopo |
|---|---|
| `a2ac29d` | baseline, emergência, antecipação transacional e decisões funcionais |
| `41340cb` | provedores locais, interpretação estruturada e fallback protegido |
| `4ceebbf` | painel gerencial, integração, contratos e orientação de emergência |
| `d19fc8f` | descarte de recuperação insegura e contagem fiel da orientação humana |
| `ce60e5f` | corpus, avaliação interna e evidências reproduzíveis de navegador |
| `e0ed1cc` | isolamento dos clientes do ensaio concorrente Windows |

O commit final de documentação e evidências pode ser identificado por `git log -1` na entrega. Sem push, merge ou publicação. `main` e `fix/critical-stabilization` preservadas.

## 19 e 20. Limitações e riscos

Geração real não validada; corpus independente não recebido; detector não é triagem e pode falhar; fila urgente depende de consulta humana; filtros não garantem anonimização ou bloqueio total de injeção. Retenção/base legal, cifra, identidade institucional, monitoramento, escala e parte dos contratos continuam pendentes. Docker/CI/Linux, validação oficial HL7 e acessibilidade com usuários não foram executados. Revisão pelo próprio executor, sem terceiro. [Riscos](15-riscos-remanescentes.md).

## 21. Recomendação para a Fase 04

Somente planejamento de ferramentas de leitura/escrita e seus gates de autorização, confirmação, idempotência, auditoria e transação. Antes de qualquer liberação: modelo real avaliado, revisão de emergência, corpus independente e contratos completos. **Nenhuma implementação da Fase 04 foi iniciada.** [Planejamento](16-planejamento-fase-04.md).
