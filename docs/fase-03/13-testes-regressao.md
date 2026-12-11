# Testes e regressão

Baseline nova: **324 testes aprovados**, `app/` **95,413%**. [Saída](evidencias/baseline.txt).

## Escopo novo

| Arquivo | Cobertura de comportamento |
|---|---|
| `tests/test_ai_core.py` | configuração local, protocolo e simulador, transporte HTTP, JSON/schema, coerência, prompts, guardrails, fonte, fallback, timeout, concorrência, telemetria |
| `tests/test_ai_integracao.py` | HTTP do assistente, histórico isolado, autorização gerencial, painel, auditoria, privacidade, estado da agenda e OpenAPI |
| `tests/test_fase03_funcional.py` | riscos residuais, antecipação e rollback, concorrência e revalidação, confirmação e configuração de retenção |
| suíte anterior | persistência sob falha, concorrência, autenticação, regras, FHIR e fluxos anteriores |

Testes normais não dependem de LM Studio. O adaptador é testado com servidor HTTP local controlado e respostas explicitamente simuladas. Uma geração real exige modelo já carregado e é verificada à parte. As asserções anteriores foram preservadas, exceto o texto exato da confirmação no CT-102, por decisão funcional autorizada.

Verificações incrementais: 47 testes de integração/portais/emergência aprovados e 131 de núcleo/segurança/arquitetura aprovados. A primeira rodada encontrou aceitação de porta zero (corrigida) e a resposta da conexão fechada variou no Windows entre recusa e timeout; o teste exige fallback nos dois casos, sem presumir tempo de recusa do sistema operacional.

Suíte completa final: **470 aprovados** (324 anteriores e 146 novos), 12 avisos, **1265,93 s**. Cobertura de `app/`: **96,713%** (2001/2069 instruções), acima da baseline de 95,413%. Cobertura conjunta de `app/` e `ml/`: **86,612%**; os scripts de avaliação são executados separadamente e não instrumentados por esta rodada de pytest. [suite-final.txt](evidencias/suite-final.txt), [cobertura-final.json](evidencias/cobertura-final.json).

## Diagnóstico do ensaio concorrente no Windows

A execução pré-revisão teve 470 aprovados. A rodada seguinte teve 469 aprovados e uma falha no teste de 120 senhas erradas: `httpx.ReadError`, **WinError 10038**, no cliente, sem resposta 5xx registrada. O banco sintético tinha 119 tentativas persistidas, indicando que uma requisição não completou o percurso. A repetição isolada dos dois testes, ainda sem alteração, passou ([registro](evidencias/login-repeticao.txt)).

O helper de carga passou a representar cada usuário com um `httpx.Client` independente. Mantém 50/120 envios, timeout de 30 s, ausência de repetição automática e todas as asserções de resposta e persistência. A verificação isolada após a mudança também passou ([registro](evidencias/login-clientes-independentes.txt)). A autenticação, o custo de hash e a trava de login não foram alterados.

Os tempos totais desses ensaios incluem preparação dos clientes e não são comparáveis ao P95 histórico de carga. Não houve novo ensaio Locust nesta fase.

O [HTTPX documenta suporte a compartilhamento entre threads](https://www.python-httpx.org/api/#client); não se conclui que o uso anterior era inválido. A [Microsoft descreve 10038 como operação sobre handle de socket inválido](https://learn.microsoft.com/en-us/windows/win32/winsock/windows-sockets-error-codes-2). A causa nativa exata não foi isolada. Usar clientes independentes retira o pool compartilhado como variável do ensaio, sem relaxar o critério. A rodada com falha permanece em [suite-final-revisada.txt](evidencias/suite-final-revisada.txt); a suíte completa final passou após esse ajuste.

## Navegador

Edge headless, perfil temporário e servidor exclusivo em loopback com banco sintético novo: **69/69 verificações**, zero falhas e nenhuma exceção JavaScript. As respostas HTTP 401/409/404 foram provocadas pelo roteiro. Foram mantidas as verificações anteriores, adaptada a contagem de abas da gerência e o novo texto de confirmação, e acrescentados painel de IA, prompts, métricas, avaliação pendente, canais de emergência e destaque urgente.

Em 375 px, sem rolagem horizontal da página nas telas verificadas, incluindo **Inteligência Artificial**. [Resultados JSON](evidencias/navegador.json), [saída](evidencias/navegador.txt), [painel desktop](evidencias/telas/14-inteligencia-artificial.png), [painel móvel](evidencias/telas/m-gerente-inteligencia.png). O teste usa DOM/DevTools, não substitui usuários, leitor de tela, outros navegadores ou aparelhos reais.

Os 12 arquivos originais, incluindo os dois bancos, conservam os SHA-256 iniciais ([conferência](evidencias/preservacao-final.json)). Ambiente virtual não recriado; nenhuma dependência de execução foi adicionada.
