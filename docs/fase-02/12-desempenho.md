# Desempenho controlado

Máquina de desenvolvimento, Windows 11, um processo Uvicorn, SQLite, banco temporário com a base de demonstração. **Não representa produção.**

## Locust: 50 usuários, 60 s ([saída](evidencias/carga-locust.txt), [CSV](evidencias/carga-stats.csv))

| Requisição | Quantidade | Falhas | Mediana | P95 |
|---|---|---|---|---|
| `POST /auth/login` | 50 | **0** | 560 ms | 610 ms |
| `GET /vagas` | 780 | 0 | 19 ms | 37 ms |
| `GET /consultas` | 486 | 0 | 18 ms | 36 ms |
| `GET /tarefas` | 161 | 0 | 19 ms | 34 ms |
| Total | 1.477 | **0** | 19 ms | 44 ms |

| Comparação com a Fase 01 | Antes | Depois |
|---|---|---|
| Logins com falha (de 50) | 9 | 0 |
| P95 do login | 5.600 ms | 610 ms |
| P95 de `GET /vagas` | 29 ms | 37 ms |
| P95 de `GET /consultas` | 27 ms | 36 ms |
| P95 de `GET /tarefas` | 24 ms | 34 ms |

As leituras ficaram cerca de 10 ms mais lentas. As causas prováveis, **não isoladas por medição**, são a expiração de ofertas na leitura de vagas, os registros de log por requisição (que antes não apareciam) e os cabeçalhos de segurança. Os valores continuam muito abaixo da meta de 500 ms.

RNF-PERF-01 (P95 de vagas ≤ 500 ms com 50 usuários): atendido neste ambiente.

## Logins simultâneos (`tests/test_login_concorrente.py`)

50 logins corretos ao mesmo tempo → todos 200. 120 senhas erradas ao mesmo tempo → todos 401, nenhum 503. Faz parte da suíte; na execução final os dois testes duraram 3,2 s e 7,2 s ([saída](evidencias/suite-final.txt)).

O custo do hash de senha (PBKDF2) não foi reduzido; ele explica a maior parte do tempo de login.

## Não medido

Carga com escrita intensa, duração longa, vários processos, rede real.
