# Fase 01 — Resultados dos testes automatizados

Executados em 10/12/2026: Windows 11, Python 3.13.14, pytest 9.2.0, pytest-cov 7.1.0.

```powershell
.\.venv\Scripts\python.exe -m pytest -v -rs -p no:cacheprovider --durations=8
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --cov=app --cov-report=term-missing
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider --cov=app --cov=ml --cov-fail-under=80
```

## Resumo

| Medida | Resultado | Referência histórica (`resultados/testes_v2.txt`) |
|---|---|---|
| Testes coletados | **65** (`test_api.py` 58, `test_portal.py` 7) | 55 |
| Aprovados | **65** | 53 |
| Reprovados | 0 | 0 |
| Ignorados | 0 | 2 (sem `fhir.resources`) |
| Erros | 0 | 0 |
| Avisos | 12 | — |
| Cobertura `app/` | **91%** (1069 instruções, 91 não cobertas) | — |
| Cobertura `app/` + `ml/` (critério do CI, mínimo 80%) | **91,42%** | 89% |
| Tempo | 87,6 s sem cobertura; 84,4 s com cobertura | 20,9 s (Linux) |

Saídas completas: [pytest_v.txt](evidencias/pytest_v.txt), [cov_app.txt](evidencias/cov_app.txt), [cov_ci.txt](evidencias/cov_ci.txt).

## Cobertura por módulo

| Módulo | Cobertura | Trechos não cobertos relevantes |
|---|---|---|
| `app/portal.py` | **80%** | confirmar e cancelar pelo portal (80-87), aceite e recusa de oferta (113-120), remarcação pela equipe (97-98) |
| `app/assistente.py` | **85%** | caminho do LLM (92-97) |
| `ml/avaliar.py` | 89% | execução por linha de comando |
| `app/main.py` | 90% | worker periódico (106-126), conclusão de tarefa com cancelamento ou remarcação (793-802) |
| `app/auth.py` | 92% | segredo ausente e token adulterado |
| `app/fhir.py` | 94% | |
| `db.py`, `ia.py`, `regras.py`, `schemas.py`, `seed.py` | 100% | |

Os trechos de `portal.py` sem teste automatizado foram exercitados manualmente nesta fase.

## O que a suíte não detecta

Os 65 testes passam e, mesmo assim, estes problemas existem:

| Lacuna | Achado |
|---|---|
| nenhum teste de negação no classificador | AU-02 |
| nenhum teste de gravação sob bloqueio ou de requisições paralelas | AU-01, AU-04 |
| só um número desconhecido por teste | AU-03 |
| nenhum teste de oferta vencida sem o job | AU-10 |
| nenhum teste de interface | AU-16, AU-24 |

## Avaliação do modelo (`python -m ml.avaliar`)

Resultado idêntico ao de `ml/metricas.json`: 217 exemplos, 2.170 previsões, acurácia 85,3%, F1 macro 0,855, precisão das ações sem tarefa 97,6%, cancelamentos incorretos 2,8 por mil, **confirmações incorretas 5,5 por mil**, 66,1% enviadas à recepção.

Há 2 textos duplicados em `ml/intencoes.csv`, o que pode inflar levemente a validação cruzada.

## Teste de carga (`tests/carga/locustfile.py`, 50 usuários, 60 s)

| Rota | Requisições | Falhas | Mediana | P95 |
|---|---|---|---|---|
| `GET /vagas` | 630 | 0 | 12 ms | 29 ms |
| `GET /consultas` | 361 | 0 | 11 ms | 27 ms |
| `GET /tarefas` | 126 | 0 | 11 ms | 24 ms |
| `POST /auth/login` | 50 | **9 (18%)** | 2.200 ms | 5.600 ms |

O requisito RNF-PERF-01 (P95 de vagas ≤ 500 ms) foi atendido. Os 9 erros de login são `500 database is locked`; o resultado histórico (`resultados/carga_stats.csv`, outro ambiente) não tinha falhas. Banco usado: o de teste da validação de interface. Saída: [carga_stats.csv](evidencias/carga_stats.csv).
