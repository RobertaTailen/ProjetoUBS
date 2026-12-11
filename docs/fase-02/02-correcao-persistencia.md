# 02.2 — AU-01: sucesso informado sem gravação (crítico, corrigido)

## Reprodução

Testes em `tests/test_persistencia.py` seguram o banco com outra conexão ou fazem o `COMMIT` falhar e conferem o que ficou gravado.

Antes da correção: **51 falharam, 29 passaram** — respostas 200/201 sem nada persistido e erros 500 ([au01-red.txt](evidencias/au01-red.txt)).

## Causa

A dependência `get_db` fazia o `COMMIT` no encerramento de um `yield`. No FastAPI instalado, o escopo padrão encerra **depois** de a resposta ser enviada; se o `COMMIT` falhasse, o cliente já tinha recebido sucesso.

## Correção (`336955b`)

- `Depends(get_db, scope="function")` em todas as rotas: a transação termina antes da resposta. `requirements.txt` passou a exigir `fastapi>=0.121`, versão que oferece o escopo.
- Erro de banco vira `application/problem+json`: **503** com `Retry-After` quando ocupado ou travado; **500** nos demais casos, sem detalhe interno.
- O log registra o molde da rota, nunca o caminho com token.

## Verificação

80 de 80 testes do cenário passaram ([au01-green.txt](evidencias/au01-green.txt)); os 65 originais continuaram verdes ([au01-regressao-65.txt](evidencias/au01-regressao-65.txt)).

## Limites

- O teste cobre contenção e falha de `COMMIT`; não simula queda de energia nem disco cheio.
- SQLite continua em modo *rollback journal*, com um único escritor por vez.
