# Fase 01 — Riscos e pendências

Nada foi corrigido: toda correção abaixo exige alteração de código e depende de aprovação.

A severidade considera o uso pretendido do produto (agendamento em UBS). Hoje o projeto é um ambiente local com dados fictícios, o que reduz a exposição real. A ausência de um item nesta lista não garante que o sistema seja seguro.

| Severidade | Quantidade |
|---|---|
| Crítica | 2 |
| Alta | 5 |
| Média | 12 |
| Baixa | 9 |

## Críticos

### AU-01 — Sucesso informado sem gravação
- **Local:** `app/main.py:38-49` (`get_db`); `requirements.txt:1`.
- **Evidência:** com um leitor externo segurando o banco por 8 s, `POST /pacientes` respondeu `201` com `id=52` em 0,02 s; depois, **0 registros** gravados e `database is locked` no log ([concorrencia.txt](evidencias/concorrencia.txt), C5). No FastAPI instalado (0.167.0), o encerramento de dependências com `yield` roda depois do envio da resposta, e o `commit` está nele.
- **Condição:** ocorre quando o `commit` falha, por exemplo bloqueio de mais de 5 s por outro processo (ferramenta de banco, backup). Todas as rotas de escrita usam essa dependência.
- **Impacto:** perda silenciosa de agendamentos, cancelamentos e auditoria.
- **Recomendação:** fazer o `commit` antes da resposta (`Depends(get_db, scope="function")` ou transação explícita no serviço), fixar a versão do FastAPI e criar teste que reproduza a falha.

### AU-02 — IA confirma quando o paciente nega
- **Local:** `app/ia.py:26,41-45,61`; `app/main.py:734-736`.
- **Evidência:** `"não confirmo"` (0,726) e `"confirmo que não vou"` (0,787) resultaram em `CONFIRMOU` e consulta `CONFIRMADA` ([ia_flow.txt](evidencias/ia_flow.txt)).
- **Impacto:** a vaga não é liberada, nenhuma tarefa é aberta, a falta se torna provável e o paciente recebe "está confirmada". Contraria o objetivo do projeto e o ADR-07.
- **Recomendação:** regra de guarda para negação antes de confirmar (encaminhar ao humano), ampliar exemplos negativos, testes de regressão. Informar na resposta como desfazer.

## Altos

| ID | Descrição e local | Evidência | Impacto | Recomendação |
|---|---|---|---|---|
| AU-03 | Mensagens de números desconhecidos diferentes caem na mesma tarefa (`main.py:341-346,727-729`) | dois números receberam `tarefa_id=14`; o motivo guarda só o primeiro | a segunda pessoa nunca é atendida | incluir o telefone na chave de deduplicação |
| AU-04 | Login paralelo, sem autenticação, derruba requisições: o hash PBKDF2 roda dentro da transação de escrita (`main.py:41-42,387-388`) | 60 simultâneos: 36 erros 500; 120: 92; teste de carga: 9/50 | indisponibilidade por qualquer cliente | não abrir transação de escrita antes de verificar a senha; limitar tentativas; avaliar WAL |
| AU-05 | Segredo padrão público (`auth.py:34-41`; `docker-compose.yml:8`) | token forjado com o segredo de desenvolvimento leu `/auditoria` e `/pacientes` (200) | acesso total sem senha se o serviço for exposto | gerar segredo aleatório na primeira execução ou exigir sempre |
| AU-06 | Contas de teste continuam válidas com `AGENDAUBS_DEMO=0` em banco já criado (`db.py:155-157`); Compose publica a porta 8000 com `DEMO=1` por padrão | `gerente/gerente123` entrou (200) com `DEMO=0` | credenciais conhecidas em implantação reaproveitando o volume | desativar contas demo quando `DEMO=0`; criar gestão de usuários; publicar só em `127.0.0.1` |
| AU-11 | Filtro de segurança clínica incompleto (`assistente.py:83`) | "quero me matar", "estou passando mal", "estou desmaiando", "dores fortes" e "posso tomar dipirona?" caíram no fallback "Procure a recepção" | risco grave: sem orientação de emergência (192/188) | ampliar detecção, tratar risco à vida com resposta própria e tarefa urgente; avaliar com conjunto de casos |

## Médios

| ID | Descrição e local | Evidência | Impacto | Recomendação |
|---|---|---|---|---|
| AU-07 | Tokens previsíveis no seed: `hist-N`, `hoje-N` (`seed.py:76,87`) | consulta futura cancelada sem login com `hoje-362`; exibe primeiro nome | afeta só dados de teste | usar `secrets.token_urlsafe` no seed |
| AU-08 | `/demo/seed` sem autenticação (`main.py:889-897`) | anônimo populou banco vazio e criou contas | só em banco vazio com `DEMO=1` | exigir gerente ou remover a rota |
| AU-09 | Sem limite de tentativas ou bloqueio de login (`main.py:385-394`) | 25 erros seguidos e depois acesso normal | força bruta | limitar por conta e origem |
| AU-10 | Oferta vencida segue reservando a vaga se o job não rodar; worker desligado por padrão (`main.py:117,245-250,476-484`) | 10 h após validade de 2 h: vaga oculta, agendar 409, aceitar 409 | vaga perdida, o oposto do objetivo | considerar `expira_em` nas consultas ou ligar o worker por padrão |
| AU-12 | Dependências sem versão fixa (`requirements*.txt`) | instalado FastAPI 0.167 e scikit-learn 1.10; `C` de `ia.py:44` sairá na 1.14 | comportamento muda sem alteração no código (ver AU-01) | arquivo de lock |
| AU-13 | ACS vê nome e histórico de faltas de todas as microáreas (`main.py:863-874`) | 4 regiões retornadas a um único usuário | excesso de acesso (LGPD, necessidade) | vincular o agente à microárea |
| AU-14 | Leituras de dados pessoais não são auditadas; banco sem cifra; texto livre de mensagens guardado sem prazo; quem acessa o arquivo remove os gatilhos (`db.py:77-137`) | análise estática | rastreabilidade e privacidade insuficientes para uso real | auditar leituras, definir retenção |
| AU-15 | Cancelar ou registrar presença pela agenda não encerra tarefas (`main.py:315-326,530-544`) | tarefa 15 `ABERTA` com consulta `CANCELADA` | recepção trabalha em itens mortos | encerrar tarefas no serviço |
| AU-16 | Recepção não cadastra nem busca pacientes pela tela (`static/index.html:361`) | teste de interface | fluxo básico indisponível ao perfil | liberar a aba de cadastro de pacientes |
| AU-17 | Equipe cancela consulta já passada (`main.py:315-320`) | consulta de 6 dias antes cancelada (200) | falta pode virar cancelamento e reduzir o absenteísmo medido | bloquear após o horário |
| AU-18 | Contrato OpenAPI incompleto (`main.py`, `portal.py`) | 48/48 operações sem esquema de resposta, 0 documentam 401/403/404/409, sem `securitySchemes` | integração e futuro Function Calling sem contrato confiável | `response_model`, `responses` e segurança Bearer |
| AU-19 | Projeto sem controle de versão | `git rev-parse` falha | sem histórico, revisão, CI ou retorno seguro | iniciar Git antes de qualquer correção, ignorando `.venv` e `*.db` |

## Baixos

| ID | Descrição e local | Recomendação |
|---|---|---|
| AU-20 | `limit=-1` contorna o teto de pacientes e auditoria (`main.py:420,879`) | `ge=1` |
| AU-21 | Entradas fracas: nome só com espaços e CPF `00000000000` aceitos (201); datas impossíveis aceitas em `/indicadores` (200) (`schemas.py:10-16`, `main.py:817-818`) | validar conteúdo e usar tipo `date` |
| AU-22 | `X-Request-ID` do cliente refletido sem limite (5.010 caracteres) e logs `INFO` da aplicação não aparecem, pois não há configuração de logging (`main.py:149-157`) | limitar formato e configurar logging |
| AU-23 | Sem cabeçalhos CSP, X-Frame-Options, nosniff, Referrer-Policy | middleware de cabeçalhos |
| AU-24 | Acessibilidade e responsividade: `th` sem `scope`, tabelas de faltosos sem cabeçalho; aviso do portal fica cortado atrás do cabeçalho (`portal.html:11`); a 375 px as ações ficam fora da área visível | ajustar marcação e layout |
| AU-25 | Quem agenda direto permanece na lista de espera (`main.py:221-279`) | rever com regra de negócio |
| AU-26 | Documentação divergente: README cita 187 exemplos (são 217) e testes ignorados; `fhir.py:113` informa versão 1.1.0; MODEL_CARD diz que toda resposta automática explica como desfazer, mas a de confirmação não (`regras.py:114`) | atualizar |
| AU-27 | Estrutura: `main.py` com 910 linhas, importações circulares, SQL duplicado, código sem efeito | separar em camadas com testes verdes |
| AU-28 | `crypto.randomUUID` exige contexto seguro: agendar pela tela deve falhar se acessado por IP em HTTP (`static/index.html:419`). Análise estática, não testado | alternativa de geração |

## Controles que funcionaram

- 20 agendamentos simultâneos na mesma vaga: 1 sucesso, 19 conflitos.
- 20 repetições com a mesma `Idempotency-Key`: uma consulta.
- 20 aceites simultâneos da mesma oferta: 1 sucesso.
- Isolamento entre pacientes e permissões por perfil.
- Senhas com PBKDF2-SHA256 e sal; SQL parametrizado (as interpolações usam nomes fixos do código); saída HTML escapada nos pontos revisados.
- Com `AGENDAUBS_DEMO=0` e sem segredo, a aplicação recusa iniciar.

## Pendências (não verificado)

- Vulnerabilidades de dependências: sem ferramenta de auditoria no projeto.
- Docker, Compose e CI: não executados.
- LM Studio com modelo real.
- Worker periódico.
- Teste de intrusão independente, contraste de cores, leitor de tela, outros navegadores.
- Validação do processo com a UBS: não houve entrevista nem visita.
