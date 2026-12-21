# EloSaúde — manual de instalação e uso

Ambiente local de testes. **Use somente dados fictícios.**

## MCP local opcional — Fase 06

No ambiente virtual existente, instale `python -m pip install -r requirements-mcp.txt`; a reprodução exata das transitivas usa também `-r requirements-mcp.lock.txt`. Execute `python -m pip check`. O backend convencional, os portais e agentes funcionam sem o SDK.

Da raiz, execute `python scripts/mcp_demo_client.py --saida resultados/mcp-demonstracao.json`. O cliente prepara exclusivamente banco temporário sintético, gera credenciais efêmeras, autentica pelo serviço anterior, inicia o servidor por stdio, negocia protocolo, descobre ferramentas autorizadas e verifica sete leituras e recusas. Encerra os subprocessos e restaura seu ambiente. Não exige LM Studio ou iniciador Windows; não usa bancos originais.

O servidor `python -m app.mcp_local.server` é uma entrada separada e exige ativação MCP, demonstração, raiz temporária identificada, banco explícito existente, segredo e token backend válidos. Não basta definir um perfil ou estabelecer stdio. O cliente fornece esse bootstrap em memória; não grave credenciais em arquivos. Timeout de 0,1–5 s, até cinco chamadas, sessão de 10–120 s, sem rede ou escrita. Não configure a raiz isolada para a execução convencional: ela ativa a proteção opt-in de testes e falha se faltar o banco explícito.

O painel gerencial mostra avaliação sintética separada, não monitora processos ativos. Nenhum parâmetro/resultado pessoal é publicado no relatório. [Identidade](fase-06/07-identidade-autorizacao.md), [segurança](fase-06/08-seguranca.md), [roteiro de três minutos](fase-06/13-demonstracao-academica.md). Gate B do modelo e Gate C continuam separados da interoperabilidade.

## Agentes experimentais da Fase 05

Use um banco sintético novo em pasta temporária, `AGENDAUBS_DEMO=1`, `AGENDAUBS_AI_AGENTS_ENABLED=1` e Uvicorn com `--host 127.0.0.1`. Não use o iniciador convencional para ensaios: ele aponta para o banco original. Não é necessário ativar IA generativa, ferramentas simuladas ou router. A orquestração tem precedência quando habilitada; ao desligá-la, os modos anteriores voltam a valer. `AGENDAUBS_AI_AGENTS_TIMEOUT_SECONDS` aceita 0,1 a 5 s, padrão 5.

No mesmo assistente, pergunte “Quais consultas tenho? Quais documentos levar?”, “Minha agenda profissional hoje? Quais documentos levar?” (profissional) ou “Indicadores deste mês? Como funciona a lista de espera?” (gerente). Não escolha um agente manualmente. Até duas áreas distintas, sequenciais; perguntas maiores ou repetidas pedem esclarecimento. Uma parte sem resposta permanece explícita. Consultas próprias por data ou próxima consulta exigem resumo completo; listas truncadas orientam à tela. Indicadores não expostos pela ferramenta são declarados indisponíveis neste resumo. Alterações usam os formulários convencionais.

O painel gerencial mostra registro, ativação, responsabilidades, perfis, leituras, média/P95 e contagens por agente/origem. O percurso da última interação contém somente códigos técnicos, sem pergunta, dados pessoais ou raciocínio privado. Chamadas de planejamento ao modelo são contadas mesmo quando nenhum agente executa; métricas de execução não incluem bloqueios e respostas legadas anteriores ao orquestrador. Avaliação do harness e tráfego local são separados.

Avaliação interna: `python -m ml.avaliar_agentes --saida docs/fase-05/evidencias/avaliacao-agentes.json`. Para corpus externo realmente reservado, congele o código em commit e execute `python -m ml.avaliar_agentes --externo --codigo-congelado HASH --corpus caminho/externo.json --saida resultado.json`. O código verifica a árvore antes de ler rótulos. Um arquivo externo não comprova independência; Gate C exige avaliador e revisão próprios. `--modelo-real` realiza somente sondas sintéticas separadas, com Llama já carregado, uma geração por processo, até 128 tokens e temperatura zero. Não execute inferência, pytest e navegador em paralelo. [Arquitetura](fase-05/02-arquitetura-agentes.md), [avaliação](fase-05/11-avaliacao-multiagente.md).

## Roteamento administrativo opcional

Para experimentar a alternativa determinística, use um banco sintético separado, `AGENDAUBS_DEMO=1` e `AGENDAUBS_AI_ROUTER_ENABLED=1`. Inicie Uvicorn somente com `--host 127.0.0.1`. O padrão é desligado; não é preciso habilitar IA generativa ou ferramentas simuladas. O prazo `AGENDAUBS_AI_ROUTER_TIMEOUT_SECONDS` aceita 0,1 a 5 segundos, padrão 5. O aplicativo não inicia geração para esse recurso.

Pergunte “Minhas consultas”, “Vagas com dentista amanhã à tarde”, “Minha lista de espera”, “Minhas ofertas”, “Quais documentos levar?”, “Indicadores deste mês” (gerente) ou “Minha agenda profissional amanhã” (profissional). Informações vêm dos serviços autorizados; consultas não reservam nem alteram registros. Pedidos ambíguos, negações ou filtros sem suporte pedem esclarecimento. Próxima consulta e contagens históricas anteriores continuam no fluxo legado.

O painel do gerente mostra regras, ML, recuperação, LLM, humano, segurança, média/P95, ferramentas, origens, fallback e gerações de apresentação dispensadas. Contadores pertencem ao processo e excluem atendimentos resolvidos antes de chegar ao router. “Sem chamada ao modelo” não é uma estimativa de chamadas que teriam acontecido.

Avaliação experimental, separada do aplicativo: `python -m ml.avaliar_roteamento --saida resultado.json`; acrescente `--modelo-real` somente com Llama já carregado e recursos disponíveis. Usa 128 tokens, temperatura zero e uma geração; não carrega modelo. Não execute em paralelo com pytest ou navegador. [Configuração manual e limites](fase-04-otimizacao/03-configuracao-llm.md), [resultados](fase-04-otimizacao/09-avaliacao-comparativa.md).

## Instalação (Windows)

Requisitos: Python 3.12 ou superior (verificado com 3.13.14).

1. Abra a pasta do projeto.
2. Execute `iniciar_windows.bat`. Ele cria o `.venv` se faltar, instala as dependências e sobe a demonstração em http://127.0.0.1:8000 usando `agendaubs_v2.db`.

Para repetir exatamente as versões verificadas: `.venv\Scripts\python.exe -m pip install -r requirements.lock.txt`.

## Configuração

| Variável | Padrão | Efeito |
|---|---|---|
| `AGENDAUBS_DEMO` | `0` | `1` cria contas e dados fictícios |
| `AGENDAUBS_SECRET` | vazio | obrigatório (32+ caracteres) quando `DEMO=0` |
| `AGENDAUBS_DB` | `agendaubs.db` | arquivo do banco |
| `AGENDAUBS_AUTO_SEED` | `1` | carrega a base de teste se o banco estiver vazio (só com `DEMO=1`) |
| `AGENDAUBS_WORKER` | `0` | processa lembretes a cada 5 minutos |
| `AGENDAUBS_URL` | `http://localhost:8000` | endereço usado no link do paciente |
| `AGENDAUBS_AI_ENABLED`, `AGENDAUBS_AI_MODEL` | desligado, vazio | AI Core local; modelo precisa estar previamente carregado |
| `AGENDAUBS_AI_PROVIDER` | lmstudio | adaptador local; simulado somente para demonstração/teste |
| `AGENDAUBS_AI_BASE_URL` | http://127.0.0.1:1234/v1 | somente loopback, definido no ambiente |
| `AGENDAUBS_AI_MODE` | sombra | assistido permite orientação validada, sem escrita |
| `AGENDAUBS_AI_TIMEOUT_SECONDS` | 5 | prazo de geração incluindo disponibilidade, até 30 s |
| `AGENDAUBS_AI_TEMPERATURE`, `AGENDAUBS_AI_MAX_TOKENS` | 0.1, 512 | geração estruturada |
| `AGENDAUBS_AI_TOOLS_ENABLED` | 0 | ferramentas desligadas; avaliação somente com DEMO=1, AI_ENABLED=1 e AI_PROVIDER=simulado |
| `AGENDAUBS_AI_TOOLS_TIMEOUT_SECONDS` | 5 | orçamento total das ferramentas, de 0,1 a 10 s |
| `AGENDAUBS_AI_TOOLS_PROTOCOL` | nativo; exemplo: estruturado | avaliação real de Llama usa a alternativa JSON Schema; aplicação continua restrita ao simulado |
| `AGENDAUBS_ARMAZENAR_TEXTO` | 1 | 0 substitui novos textos de entrada por marcador |
| `AGENDAUBS_RETENCAO_TEXTO_DIAS_PROPOSTA` | vazio | proposta pendente do DPO, sem exclusões automáticas |

Os nomes antigos `AGENDAUBS_LLM` e `AGENDAUBS_LLM_MODEL` continuam como aliases de ENABLED e MODEL. A antiga reescrita livre foi substituída por saída estruturada. O modelo principal da Fase 04 é `llama-3.2-1b-instruct`, Q8_0, carregado pelo usuário no servidor local. Avaliações usam temperatura 0, até 256 tokens, chamadas sequenciais e limite de uma geração simultânea por processo. Não carregar Qwen ou múltiplos modelos. A geração real teve falhas e timeouts; ferramentas reais continuam bloqueadas. [Resultados e configuração atual](fase-04/02-validacao-llm-real.md).

## Contas da demonstração

A senha é o nome de usuário seguido de `123`: `gerente`, `recepcao`, `acs`, `paciente`, `paciente2`, `profissional`, `integracao`.

## Uso por perfil

**Recepção** — *Agenda do dia*: resumo do dia, agendar (com busca de paciente), cancelar, remarcar, registrar presença ou falta. *Pacientes*: buscar por nome, CPF ou CNS e cadastrar. *Tarefas*: resolver ligações, remarcações e perguntas. **Tarefas "URGENTE" aparecem primeiro: ligue imediatamente.** *Lista de espera*: registrar interesse e responder ofertas.

**Gerente** — tudo o que a recepção faz, mais *Indicadores* (tela inicial; comparecimento, absenteísmo, confirmações, vagas oferecidas, aceitas e reaproveitadas, indicadores da IA, faltas por região) e *Cadastros* (profissionais e agendas). *Lembretes* gera prévias e permite simular respostas.

**Paciente** — ver, confirmar, cancelar e remarcar as próprias consultas; entrar na lista de espera; perguntar ao assistente. O assistente não faz avaliação clínica.

**IA (técnico) (gerente)** — aba secundária para a equipe técnica; o gerente faz perguntas administrativas na tela *Indicadores*. Estado do AI Core, disponibilidade do modelo, modo, contagens, tempos, falhas, fallback, bloqueios, orientações humanas, versões de prompts e avaliações internas. A seção de ferramentas mostra sete contratos, perfis, gates pendentes, chamadas, origem simulada/real, média/P95 e erros. A consulta administrativa usa o mesmo assistente para indicadores agregados, conhecimento e vagas autorizados. As métricas pertencem ao processo e reiniciam com a aplicação; a origem simulada fica identificada. Não há configuração de modelo ou liberação de ferramentas pela tela.

**Antecipação** — uma consulta marcada pode coexistir com interesse na lista. Ao aceitar uma vaga anterior do mesmo tipo, o sistema substitui uma única consulta equivalente posterior. A tela pede confirmação; se falhar, a anterior permanece. Mais de uma consulta equivalente exige ajuda da recepção.

**Confirmação por engano** — abra Minhas consultas para remarcar ou cancelar, ou procure a recepção. Ler a orientação não cancela nada; a ação de cancelamento exige confirmação.

Os canais 192 (SAMU) e 188 (CVV, apoio emocional) ficam visíveis nas telas. A fila não é monitorada continuamente e o aplicativo não aciona socorro. Em risco, procure o serviço apropriado diretamente.

**Profissional** — consultar a própria agenda do dia e usar o mesmo assistente para orientações; na avaliação simulada, perguntar “Minha agenda profissional amanhã”. O assistente não consulta a agenda de outro profissional.

**Ferramentas em avaliação** — com as quatro configurações explícitas indicadas acima, o paciente pode perguntar “Quais consultas tenho?”, “Tem vaga em AAAA-MM-DD de manhã?”, “Estou na lista de espera?” e “Existe oferta para mim?”. Resultados aparecem em cartões e não reservam vagas; números/documentos pessoais não são solicitados como parâmetros. Texto sem resposta na base ou falha no provedor/backend mostra orientação segura, sem inventar dados. Enter envia, Shift+Enter insere linha e o foco volta ao campo. Links levam aos formulários; cancelamento, remarcação e aceite continuam exigindo suas confirmações convencionais.

Modelo real não pode ativar essas ferramentas nesta entrega; a configuração restrita fica desligada por padrão. [Situação da validação e gates](fase-04/02-validacao-llm-real.md).

**ACS** — faltas das microáreas vinculadas ao seu login.

## Se algo der errado

| Mensagem | O que significa | O que fazer |
|---|---|---|
| "Sem conexão com o servidor. Nada foi confirmado." | a tela não alcançou a API | verificar o servidor e repetir |
| "Serviço temporariamente indisponível" | o banco estava ocupado; nada foi gravado | repetir em alguns segundos |
| "Muitas tentativas" | 5 senhas erradas | aguardar 15 minutos |
| Aplicação não inicia pedindo `AGENDAUBS_SECRET` | falta configuração | definir o segredo ou `AGENDAUBS_DEMO=1` |
| Painel ou busca ativa vazios | período sem dados, ou ACS sem microárea | ajustar o período |
