# EloSaúde

A [Fase 06](docs/fase-06/STATUS.md) acrescenta um adaptador MCP opcional por `stdio`, cliente independente e proteção de banco temporário. Instale o SDK separado com `python -m pip install -r requirements-mcp.txt` e execute `python scripts/mcp_demo_client.py`. A demonstração cria somente dados sintéticos, autentica pelo backend, compara as sete leituras e encerra os subprocessos; não exige LM Studio nem abre porta MCP. Os agentes continuam usando o executor diretamente. Padrão desligado, sem escrita, geração real no aplicativo ou liberação remota. [Manual](docs/fase-06/06-cliente-demonstracao.md).

A [Fase 05 experimental](docs/fase-05/STATUS.md) acrescenta agentes de agendamento, conhecimento e gestão, coordenados sobre o router e as sete leituras existentes. `AGENDAUBS_AI_AGENTS_ENABLED=1` exige `AGENDAUBS_DEMO=1`, dados sintéticos e servidor em loopback. Padrão desligado; até duas responsabilidades distintas por interação, sem geração no aplicativo ou escrita autônoma. Os agentes não dependem do adaptador MCP opcional da Fase 06. O funcionamento determinístico não aprova os Gates B do modelo ou C independente.

A otimização complementar acrescenta [roteamento administrativo local](docs/fase-04-otimizacao/14-relatorio-final.md), com regras, ML, FAQ e respostas derivadas das sete leituras controladas. `AGENDAUBS_AI_ROUTER_ENABLED=1` exige demonstração com dados sintéticos; padrão desligado. Essa alternativa não chama o LLM no aplicativo. O seletor compacto do Llama fica no harness experimental; gates pendentes não liberam geração ou escrita autônoma.

Agendamento com lembretes automáticos, **IA que entende a resposta do paciente**, fila de tarefas da recepção e lista de espera, para reduzir faltas numa UBS.

**Status:** ambiente local de testes; não homologado nem implantado em produção. Não usar em atendimentos reais ou com dados reais de pacientes. Cadastros, profissionais, agendas e mensagens são fictícios. As regiões foram informadas pelo usuário e não foram confirmadas como área oficial da UBS Fátima. Consulte [contexto local e limites de validação](docs/PESQUISA_VICOSA.md).

## Como rodar (demonstração local)

No Windows, `iniciar_windows.bat` prepara o ambiente e sobe a demonstração. Manualmente:

```powershell
py -m venv .venv                                   # só se a pasta .venv ainda não existir
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-dev.txt
$env:AGENDAUBS_DEMO = "1"
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

No Linux ou macOS: `AGENDAUBS_DEMO=1 uvicorn app.main:app` com o ambiente virtual ativado.

A demonstração **precisa ser pedida** com `AGENDAUBS_DEMO=1`. Sem isso não há contas nem dados de teste, e a aplicação só inicia com `AGENDAUBS_SECRET` de 32 caracteres ou mais (veja `.env.example`; use `--env-file .env`). Ainda não existe cadastro de usuários para uso fora da demonstração.

- Tela: http://localhost:8000. Em um banco vazio, a base de teste (30 pacientes fictícios, 20 dias úteis de histórico, tarefas e lista de espera) é carregada na inicialização.
- API documentada (OpenAPI 3.1): http://localhost:8000/docs
- Testes: `pytest -q --cov=app --cov=ml`
- Avaliações da IA: `python -m ml.avaliar`, `python -m ml.avaliar_acoes`, `python -m ml.avaliar_seguranca`
- Avaliação do AI Core: `python -m ml.avaliar_ai_core` (sem LLM); `--modelo-real` somente com modelo local já carregado.
- Avaliação de ferramentas: `python -m ml.avaliar_ferramentas`; o roteiro simulado verifica infraestrutura. A coluna real fica pendente sem instância conversacional carregada.
- Teste de carga: instruções em `tests/carga/locustfile.py`
- Business case: `python -m negocio.business_case`

Com Docker (não validado nesta entrega): `AGENDAUBS_DEMO=1 docker compose up --build`. A porta é publicada apenas em `127.0.0.1`.

O carregamento automático só ocorre com o banco vazio; reiniciar não apaga nem duplica dados. `AGENDAUBS_AUTO_SEED=0` desativa. Para uma base limpa, aponte `AGENDAUBS_DB` para um arquivo novo.

### Credenciais de teste

| Usuário | Senha | Perfil | Vê |
| --- | --- | --- | --- |
| gerente | gerente123 | gerente | tudo |
| recepcao | recepcao123 | recepção | agenda, tarefas, lista de espera |
| acs | acs123 | agente comunitário | só a busca ativa de faltosos |
| paciente | paciente123 | paciente | próprias consultas e assistente |
| paciente2 | paciente2123 | paciente | segundo usuário para verificar isolamento |
| profissional | profissional123 | profissional | própria agenda |
| integracao | integracao123 | integração | webhook de mensagens, worker, FHIR |

Essas credenciais só funcionam com `AGENDAUBS_DEMO=1`. Fora da demonstração elas são recusadas, mesmo que o banco as contenha.

## Verificação manual dos fluxos

1. Entrar como `gerente`; a base fica pronta na inicialização do sistema.
2. **Indicadores** (tela inicial do gestor): consultar os indicadores calculados sobre dados fictícios; o que está fora da meta aparece em amarelo.
3. **Lembretes → Gerar prévias**: visualize a prévia do lembrete de 48h da Maria. Nenhuma mensagem é enviada.
4. Na caixa de resposta, escreva como paciente:
   - `vou sim, obrigada!` → a IA confirma sozinha e responde à paciente;
   - gere outra prévia e teste também `dá pra mudar pra quinta?` → vira tarefa de **remarcar** para a recepção;
   - `não vou poder ir` → a consulta continua marcada e o paciente recebe o link para confirmar o cancelamento.
5. **Tarefas**: aparece "Ligar: sem resposta" para quem tem consulta em menos de 12h e não respondeu. Clique em **Confirmou**.
6. **Agenda do dia**: cancele a consulta das 09:00 do 2º dia útil e veja, em **Lista de espera**, a vaga oferecida a quem tem prioridade 1.
7. Saia e entre como `acs`: o perfil tem acesso à busca ativa, com os pacientes agrupados por região e os que mais faltaram primeiro.
   Entre também como `paciente` (celular) para ver a próxima consulta em destaque, os próximos horários e o assistente.
8. Abra `/docs` e mostre `GET /fhir/Appointment?date=...`: a agenda em FHIR R4.

## Estrutura

```
app/
  main.py        monta a aplicação: erros RFC 9457, cabeçalhos, OpenAPI, ciclo de vida
  comum.py       transação, relógio e auditoria
  rotas/         HTTP e autorização (sem SQL)
  servicos/      casos de uso: acesso, cadastro, agendamento, lista de espera, comunicação, gestão
  regras.py      regras de negócio puras
  ia/            AI Core: classificador, guarda, emergência, assistente, provedores,
                 prompts versionados, contratos, guardrails, telemetria e ferramentas
                 de leitura com executor limitado (sem banco)
  integracoes/   tradução para FHIR (somente leitura)
  auth.py  db.py  schemas.py  seed.py  erros.py
  static/        telas em HTML e JavaScript puro
ml/              dados, avaliações e model card
tests/           testes automatizados (inclui test_arquitetura.py) e carga
docs/            produto, manual e relatórios das fases
```

Documentos: [produto e requisitos](docs/PRODUTO.md) · [manual](docs/MANUAL.md) · [ferramentas e ADRs](docs/fase-04/03-arquitetura-ferramentas.md) · [Fase 04](docs/fase-04/16-relatorio-final.md) · [histórico da Fase 03](docs/fase-03/17-relatorio-final.md) · [histórico da Fase 02](docs/fase-02/16-relatorio-final.md)

## Limites antes de uso real

| Ambiente local de testes | Necessário antes de uma implantação real |
| --- | --- |
| SQLite | PostgreSQL gerenciado, hospedado no Brasil |
| Mensagens não são enviadas; processamento é manual ou worker local | Integração validada com provedor de mensagens e monitoramento operacional |
| Token local assinado com HMAC | Provedor de identidade institucional e gestão segura de credenciais |
| Classificador de intenção e detector de emergência com dados sintéticos | Avaliação independente, governança clínica e validação antes de automatizar ações |
| Integração FHIR de leitura em testes | Validação de conformidade e integração com os sistemas institucionais |

Não houve implantação pública, homologação institucional, auditoria independente de segurança ou validação de fluxo com a UBS. O serviço não deve ser usado para atendimento real.

## Configuração adicional

- Abra o portal pelo login `paciente` após carregar a base de teste. Para testar remarcação, escolha um horário futuro do mesmo tipo.
- No login `profissional`, veja somente a agenda vinculada.
- O cancelamento via mensagem da IA agora pede confirmação explícita pelo link; não cancela sozinho.
- A FAQ com recuperação TF-IDF funciona sem chave, internet ou LLM. O assistente usa serviços de leitura do próprio histórico. O AI Core opcional interpreta solicitações administrativas com JSON validado, guardrails e fallback. Configure as variáveis `AGENDAUBS_AI_*` de `.env.example`; o padrão é geração desligada e modo sombra. O modo assistido orienta para os formulários e nunca escreve na agenda. Na Fase 04, o modelo principal passou a ser `llama-3.2-1b-instruct`, já carregado pelo usuário: avaliação local sequencial com uma geração por processo. A alternativa de ferramentas usa JSON Schema e executor Python, sem afirmar suporte nativo. Ferramentas reais continuam bloqueadas na aplicação; os resultados sintéticos mínimos só foram enviados ao modelo no harness de avaliação. [Validação, limitações e configuração atual](docs/fase-04/02-validacao-llm-real.md).
- O gerente dispõe da aba **IA (técnico)** (secundária, só para a equipe técnica), com status, modelo, métricas do processo, versões dos prompts e avaliações internas sintéticas. Os canais 192/188 ficam visíveis nos portais; a fila não é monitorada continuamente e não aciona socorro.
- A Fase 04 acrescenta sete ferramentas de leitura, registro, executor, cartões e métricas no mesmo assistente/painel. O padrão é **desligado** (`AGENDAUBS_AI_TOOLS_ENABLED=0`). Avaliação simulada exige `DEMO=1`, `AI_ENABLED=1`, `AI_PROVIDER=simulado` e `AI_TOOLS_ENABLED=1`, todas com prefixo `AGENDAUBS_`. Ferramentas com modelo real continuam bloqueadas: validação real e avaliação independente estão pendentes. Não existem ferramentas de escrita executáveis. [Contratos e permissões](docs/fase-04/07-matriz-permissoes.md).
- Quem já agendou pode permanecer na lista para antecipar consulta equivalente. Aceitar uma oferta anterior substitui uma única consulta futura do mesmo tipo de profissional em transação; falha preserva a original e solicitações de outros tipos permanecem.
- Retenção e base legal continuam pendentes do DPO. `AGENDAUBS_ARMAZENAR_TEXTO=0` evita guardar novos textos de entrada; a proposta de prazo não ativa exclusões nem altera registros anteriores. Somente dados sintéticos.
- Para processar lembretes de teste a cada cinco minutos, configure `AGENDAUBS_WORKER=1` antes de iniciar. Use apenas um processo.
- Use uma base nova (por exemplo, `AGENDAUBS_DB=agendaubs_v2.db`) para garantir os vínculos de teste. Não sobrescreva dados existentes.
- Acesse somente localmente com dados fictícios. No Windows, use `py -m venv .venv`, `.venv\Scripts\python.exe -m pip install -r requirements.txt` e `.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000`.

## Verificação automatizada

Regressão atual: **973 testes aprovados**, cobertura `app/` **97,531%**, navegador **90/90 desligado e 112/112 com agentes**. A Fase 06 verificou sete leituras equivalentes entre executor direto e MCP stdio, quatro bloqueios esperados e quatro subprocessos encerrados, sem LLM. [Testes e navegador](docs/fase-06/12-testes-regressao.md), [relatório da Fase 06](docs/fase-06/16-relatorio-final.md). Agentes determinísticos e MCP são experimentais e opcionais; geração por Llama continua somente no harness, com Gate B do modelo insuficiente e Gate C independente pendente. Docker, CI e validação oficial HL7 FHIR não foram executados. Memória persistente e RAG vetorial permanecem planejados.
