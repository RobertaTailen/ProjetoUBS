# Estrutura do projeto ao fim da Fase 02

```
app/
  main.py            montagem da aplicação
  comum.py erros.py  núcleo compartilhado
  auth.py db.py schemas.py regras.py seed.py
  assistente.py      compatibilidade (aponta para ia/assistente.py)
  rotas/             autenticacao, cadastro, agendamento, lista_espera,
                     comunicacao, gestao, portal, fhir, dependencias
  servicos/          acesso, cadastro, agendamento, lista_espera, ofertas,
                     tarefas, comunicacao, gestao
  ia/                classificador, guarda, emergencia, assistente, provedor
  integracoes/       fhir
  static/            index.html, portal.html, elosaude.svg
ml/                  intencoes.csv, avaliacao_*.csv, avaliar*.py, MODEL_CARD.md
tests/               12 arquivos de teste, conftest.py, carga/
docs/                PRODUTO.md, MANUAL.md, fase-01/, fase-02/
```

## Arquivos alterados em relação à baseline `c739705`

| Tipo | Arquivos | Justificativa |
|---|---|---|
| Criados em `app/` | `comum.py`, `erros.py`, `ia/*`, `rotas/*`, `servicos/*`, `integracoes/*` | modularização; `guarda`, `emergencia` e `provedor` vêm das correções |
| Movidos ou removidos | `ia.py` → `ia/classificador.py`; `fhir.py` e `portal.py` redistribuídos | idem |
| Modificados em `app/` | `main.py`, `auth.py`, `db.py`, `schemas.py`, `regras.py`, `seed.py`, `assistente.py`, `static/*.html` | correções e telas |
| Configuração | `docker-compose.yml`, `requirements.txt`, `requirements.lock.txt`, `.env.example` | AU-01, 05, 06, 12 |
| IA | `MODEL_CARD.md`, `avaliacao_*.csv`, `avaliar_acoes.py`, `avaliar_seguranca.py` | avaliação separada e reproduzível |
| Testes | 11 arquivos novos; `test_portal.py` ajustado só na preparação (`demo/seed` agora autenticado) | regressão |
| Documentos | `README.md`, `docs/` | AU-26 e entregas |

Os 65 testes originais permanecem; nenhuma asserção deles foi alterada.

## Dependências

Nenhuma biblioteca nova instalada. `fastapi>=0.121` em `requirements.txt` (instalado: 0.167.0).
