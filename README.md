# EloSaúde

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
2. **Painel**: consultar os indicadores calculados sobre dados fictícios.
3. **Lembretes e IA → Gerar prévias**: visualize a prévia do lembrete de 48h da Maria. Nenhuma mensagem é enviada.
4. Na caixa de resposta, escreva como paciente:
   - `vou sim, obrigada!` → a IA confirma sozinha e responde à paciente;
   - gere outra prévia e teste também `dá pra mudar pra quinta?` → vira tarefa de **remarcar** para a recepção;
   - `não vou poder ir` → a consulta continua marcada e o paciente recebe o link para confirmar o cancelamento.
5. **Tarefas**: aparece "Ligar: sem resposta" para quem tem consulta em menos de 12h e não respondeu. Clique em **Confirmou**.
6. **Recepção**: cancele a consulta das 09:00 do 2º dia útil e veja, em **Lista de espera**, a vaga oferecida a quem tem prioridade 1.
7. Saia e entre como `acs`: o perfil tem acesso à busca ativa.
8. Abra `/docs` e mostre `GET /fhir/Appointment?date=...`: a agenda em FHIR R4.

## Estrutura

```
app/
  main.py        monta a aplicação: erros RFC 9457, cabeçalhos, OpenAPI, ciclo de vida
  comum.py       transação, relógio e auditoria
  rotas/         HTTP e autorização (sem SQL)
  servicos/      casos de uso: acesso, cadastro, agendamento, lista de espera, comunicação, gestão
  regras.py      regras de negócio puras
  ia/            classificador, guarda, emergência, assistente (sem acesso ao banco)
  integracoes/   tradução para FHIR (somente leitura)
  auth.py  db.py  schemas.py  seed.py  erros.py
  static/        telas em HTML e JavaScript puro
ml/              dados, avaliações e model card
tests/           testes automatizados (inclui test_arquitetura.py) e carga
docs/            produto, manual e relatórios das fases
```

Documentos: [produto e requisitos](docs/PRODUTO.md) · [manual](docs/MANUAL.md) · [arquitetura](docs/fase-02/07-arquitetura.md) · [relatório da Fase 02](docs/fase-02/16-relatorio-final.md)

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
- A FAQ com recuperação TF-IDF funciona sem chave, internet ou LLM. O assistente do portal tem interface de chat, sugestões rápidas e envio por Enter; a conversa é temporária e não fica salva após sair. Ele responde perguntas sobre a próxima consulta, comparecimentos e faltas usando apenas o histórico da conta autenticada; essas consultas usam o banco local e não enviam dados pessoais ao modelo generativo. Para experimentar geração local, execute o servidor LM Studio na porta 1234, configure `AGENDAUBS_LLM=1` e `AGENDAUBS_LLM_MODEL` com o identificador do modelo carregado. A API retorna um rascunho separado do texto institucional, que não é mostrado automaticamente ao paciente. Teste opcional não validado nesta entrega.
- Para processar lembretes de teste a cada cinco minutos, configure `AGENDAUBS_WORKER=1` antes de iniciar. Use apenas um processo.
- Use uma base nova (por exemplo, `AGENDAUBS_DB=agendaubs_v2.db`) para garantir os vínculos de teste. Não sobrescreva dados existentes.
- Acesse somente localmente com dados fictícios. No Windows, use `py -m venv .venv`, `.venv\Scripts\python.exe -m pip install -r requirements.txt` e `.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000`.

## Verificação automatizada

O resultado da última execução está em [docs/fase-02/11-testes-regressao.md](docs/fase-02/11-testes-regressao.md). Docker, CI e a validação oficial HL7 FHIR não foram executados.
