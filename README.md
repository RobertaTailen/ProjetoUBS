# EloSaúde

Agendamento com lembretes automáticos, **IA que entende a resposta do paciente**, fila de tarefas da recepção e lista de espera, para reduzir faltas numa UBS.

**Status:** ambiente local de testes; não homologado nem implantado em produção. Não usar em atendimentos reais ou com dados reais de pacientes. Cadastros, profissionais, agendas e mensagens são fictícios. As regiões foram informadas pelo usuário e não foram confirmadas como área oficial da UBS Fátima. Consulte [contexto local e limites de validação](docs/PESQUISA_VICOSA.md).

## Como rodar

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
uvicorn app.main:app --reload
```

- Tela: http://localhost:8000. Em um banco vazio, a base de teste é carregada automaticamente na inicialização; entre com uma credencial de teste.
  A carga inclui 30 pacientes fictícios, 20 dias úteis de histórico para as três especialidades,
  consultas em todos os estados, tarefas abertas dos três tipos e ofertas/listas de espera.
- API documentada (OpenAPI 3.1): http://localhost:8000/docs
- Testes: `pytest -q --cov=app --cov=ml` (os números originais não representam a v2)
- Métricas da IA: `python -m ml.avaliar`
- Business case: `python -m negocio.business_case`

Com Docker: `docker compose up --build`. A configuração fornecida é apenas para execução local; não exponha o serviço publicamente.

O carregamento automático ocorre apenas quando o banco está vazio; reiniciar o sistema não apaga nem duplica dados existentes. Configure `AGENDAUBS_AUTO_SEED=0` para desativá-lo. Para recriar uma base limpa, pare o servidor e remova somente o banco de teste configurado em `AGENDAUBS_DB` (no `iniciar_windows.bat`, `agendaubs_v2.db`).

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

Essas credenciais são exclusivas para testes locais. Não as utilize em um ambiente real. Para desativar as contas de teste, configure `AGENDAUBS_DEMO=0`.

## Verificação manual dos fluxos

1. Entrar como `gerente`; a base fica pronta na inicialização do sistema.
2. **Painel**: consultar os indicadores calculados sobre dados fictícios.
3. **Lembretes e IA → Gerar prévias**: visualize a prévia do lembrete de 48h da Maria. Nenhuma mensagem é enviada.
4. Na caixa de resposta, escreva como paciente:
   - `vou sim, obrigada!` → a IA confirma sozinha e responde à paciente;
   - gere outra prévia e teste também `dá pra mudar pra quinta?` → vira tarefa de **remarcar** para a recepção.
5. **Tarefas**: aparece "Ligar: sem resposta" para quem tem consulta em menos de 12h e não respondeu. Clique em **Confirmou**.
6. **Recepção**: cancele a consulta das 09:00 do 2º dia útil e veja, em **Lista de espera**, a vaga oferecida a quem tem prioridade 1.
7. Saia e entre como `acs`: o perfil tem acesso à busca ativa.
8. Abra `/docs` e mostre `GET /fhir/Appointment?date=...`: a agenda em FHIR R4.

## Estrutura

```
app/
  regras.py     regras de negócio puras
  ia.py         classificador de intenção (TF-IDF + regressão logística)
  main.py       API REST: rotas, serviços, erros RFC 9457, webhook de mensagens, tarefas
  fhir.py       fachada FHIR R4 (Patient, Practitioner, Schedule, Slot, Appointment)
  auth.py       login, token assinado e perfis
  schemas.py    contratos de entrada (viram o OpenAPI)
  db.py         SQLite + índice único + auditoria somente de inclusão
  seed.py       dados fictícios de teste
  static/index.html  front-end (HTML + JS puro)
ml/
  intencoes.csv  187 exemplos rotulados (escritos pela equipe)
  avaliar.py     validação cruzada 5x10 -> métricas do model card
  MODEL_CARD.md  o que o modelo faz, como foi avaliado e seus limites
negocio/business_case.py  consultas e custo por mês, com premissas explícitas
tests/test_api.py         testes automatizados da API
tests/carga/locustfile.py teste de carga
resultados/               resultados do teste de carga e do business case
Dockerfile, docker-compose.yml, .github/workflows/ci.yml
```

## Limites antes de uso real

| Ambiente local de testes | Necessário antes de uma implantação real |
| --- | --- |
| SQLite | PostgreSQL gerenciado, hospedado no Brasil |
| Mensagens não são enviadas; processamento é manual ou worker local | Integração validada com provedor de mensagens e monitoramento operacional |
| Token local assinado com HMAC | Provedor de identidade institucional e gestão segura de credenciais |
| Classificador de intenção com dados sintéticos | Avaliação independente, governança clínica e validação antes de automatizar ações |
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

Consulte `resultados/testes_v2.txt` para o resultado efetivamente executado. As duas verificações com modelos FHIR foram ignoradas por ausência de `fhir.resources` no ambiente; instale as dependências de desenvolvimento para executá-las. A sintaxe dos dois scripts de interface foi verificada com Node.js; não foi feito teste visual interativo de navegador.
