# Estratégia de testes e resultado final

## Resultado (10/12/2026, Windows 11, Python 3.13.14)

```
pytest --cov=app --cov=ml --cov-fail-under=80
324 passed in 580.24s
```

| Medida | Baseline | Final |
|---|---|---|
| Testes aprovados | 65 | 324 |
| Falhas | 0 | 0 |
| Cobertura de `app/` | 91% (1.069 instruções) | 95% (1.548 instruções) |
| Cobertura de `app/` + `ml/` (critério do CI, mínimo 80%) | | 87,6% |

[Saída completa](evidencias/suite-final.txt). Os dois avaliadores novos em `ml/` não são exercitados pela suíte (são executados à parte), o que reduz o número combinado. `ia/provedor.py` (56%) tem sem teste o caminho que chama o modelo local.

## Arquivos

| Arquivo | Testes | Assunto |
|---|---|---|
| `test_api.py` | 58 | original: API, regras, FHIR, IA |
| `test_portal.py` | 7 | original: portais e assistente |
| `test_persistencia.py` | 80 | AU-01 |
| `test_guarda.py` | 104 | AU-02 e revisão |
| `test_emergencia.py` | 22 | AU-11 |
| `test_correcoes.py` | 20 | médios e baixos |
| `test_seguranca_auth.py` | 12 | autenticação |
| `test_arquitetura.py` | 6 | dependências entre camadas |
| `test_mensagens.py` | 5 | AU-03 |
| `test_ofertas.py` | 4 | AU-10 e indicadores |
| `test_fhir.py` | 4 | fachada FHIR |
| `test_login_concorrente.py` | 2 | AU-04 |

Os 65 testes originais permanecem sem alteração de asserções.

## Método

Teste que falha → correção → teste que passa → regressão → commit. As execuções vermelhas salvas estão em `evidencias/*-red.txt`.

## Outras verificações

| Verificação | Resultado |
|---|---|
| Navegador | 58 de 58 ([usabilidade](06-usabilidade.md)) |
| Carga | 1.477 requisições, 0 falhas ([desempenho](12-desempenho.md)) |
| Avaliações da IA | [10-avaliacao-ia](10-avaliacao-ia.md) |
| Autorização das 49 operações por perfil | sem acesso indevido |
| `pip check` | sem conflitos |
| OpenAPI | comparado ([arquitetura](07-arquitetura.md)) |
| Compatibilidade com o banco existente | conferida em **cópia** |

## Não validado

Docker e Compose (Docker não está instalado), CI (sem remoto), Python 3.12 e Linux, vulnerabilidades de dependências, validador oficial HL7 FHIR, leitor de tela, outros navegadores, LM Studio, worker periódico em execução prolongada e início em ambiente limpo (não foi criado outro ambiente virtual).
