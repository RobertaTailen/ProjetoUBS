# EloSaúde — manual de instalação e uso

Ambiente local de testes. **Use somente dados fictícios.**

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
| `AGENDAUBS_ARMAZENAR_TEXTO` | 1 | 0 substitui novos textos de entrada por marcador |
| `AGENDAUBS_RETENCAO_TEXTO_DIAS_PROPOSTA` | vazio | proposta pendente do DPO, sem exclusões automáticas |

Os nomes antigos `AGENDAUBS_LLM` e `AGENDAUBS_LLM_MODEL` continuam como aliases de ENABLED e MODEL. A antiga reescrita livre foi substituída por saída estruturada. [Passos de configuração local](fase-03/05-integracao-lmstudio.md). Não há geração real validada nesta entrega, pois os modelos estavam descarregados.

## Contas da demonstração

A senha é o nome de usuário seguido de `123`: `gerente`, `recepcao`, `acs`, `paciente`, `paciente2`, `profissional`, `integracao`.

## Uso por perfil

**Recepção** — *Recepção*: agenda do dia, agendar, cancelar, registrar presença ou falta. *Pacientes*: buscar por nome, CPF ou CNS e cadastrar. *Tarefas*: resolver ligações, remarcações e perguntas. **Tarefas "URGENTE" aparecem primeiro: ligue imediatamente.** *Lista de espera*: registrar interesse e responder ofertas.

**Gerente** — tudo o que a recepção faz, mais *Painel* (absenteísmo, confirmações, vagas oferecidas, aceitas e reaproveitadas, indicadores da IA, faltas por região) e *Cadastros* (profissionais e agendas). *Lembretes e IA* gera prévias e permite simular respostas.

**Paciente** — ver, confirmar, cancelar e remarcar as próprias consultas; entrar na lista de espera; perguntar ao assistente. O assistente não faz avaliação clínica.

**Inteligência Artificial (gerente)** — estado do AI Core, disponibilidade do modelo, modo, contagens, tempos, falhas, fallback, bloqueios, orientações humanas, versões de prompts e avaliações internas. As métricas pertencem ao processo e reiniciam com a aplicação; a origem simulada fica identificada. Não há configuração de modelo pela tela.

**Antecipação** — uma consulta marcada pode coexistir com interesse na lista. Ao aceitar uma vaga anterior do mesmo tipo, o sistema substitui uma única consulta equivalente posterior. A tela pede confirmação; se falhar, a anterior permanece. Mais de uma consulta equivalente exige ajuda da recepção.

**Confirmação por engano** — abra Minhas consultas para remarcar ou cancelar, ou procure a recepção. Ler a orientação não cancela nada; a ação de cancelamento exige confirmação.

Os canais 192 (SAMU) e 188 (CVV, apoio emocional) ficam visíveis nas telas. A fila não é monitorada continuamente e o aplicativo não aciona socorro. Em risco, procure o serviço apropriado diretamente.

**Profissional** — consultar a própria agenda do dia.

**ACS** — faltas das microáreas vinculadas ao seu login.

## Se algo der errado

| Mensagem | O que significa | O que fazer |
|---|---|---|
| "Sem conexão com o servidor. Nada foi confirmado." | a tela não alcançou a API | verificar o servidor e repetir |
| "Serviço temporariamente indisponível" | o banco estava ocupado; nada foi gravado | repetir em alguns segundos |
| "Muitas tentativas" | 5 senhas erradas | aguardar 15 minutos |
| Aplicação não inicia pedindo `AGENDAUBS_SECRET` | falta configuração | definir o segredo ou `AGENDAUBS_DEMO=1` |
| Painel ou busca ativa vazios | período sem dados, ou ACS sem microárea | ajustar o período |
