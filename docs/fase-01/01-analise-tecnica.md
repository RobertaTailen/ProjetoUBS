# Fase 01 — Análise técnica

Data: 10/12/2026. Escopo: leitura integral do código, preparação do ambiente e execução local. Nenhum arquivo de código, teste, configuração ou banco existente foi alterado.

## 1. Diagnóstico

O projeto é um monólito FastAPI pequeno, legível e com boa cobertura de testes. Os fluxos principais funcionam por API e por interface. As regras de negócio centrais estão isoladas em funções puras, a concorrência na ocupação de vagas está protegida e o isolamento entre pacientes foi confirmado.

Há dois problemas críticos que os testes existentes não detectam:

1. A API pode responder sucesso sem gravar o dado (AU-01).
2. A IA pode confirmar uma consulta quando o paciente diz que não vai (AU-02).

Detalhes e demais achados em [05-riscos-e-pendencias.md](05-riscos-e-pendencias.md).

## 2. Ambiente

| Item | Resultado |
|---|---|
| Sistema | Windows 11 Home Single Language 10.0.26100, AMD64 |
| Python disponível | 3.12.10 e 3.13.14 (Microsoft Store) |
| Ambiente virtual | `.venv` **já existia**, com Python 3.13 |
| Dependências | `requirements.txt` e `requirements-dev.txt` instalados; `pip check`: sem conflitos |
| FHIR | `fhir.resources` 8.4.0 instalado; os 2 testes antes ignorados agora executam |
| Portas | 8000 livre no início; 1234 passou a responder durante a sessão (LM Studio) |
| Docker, Node.js | não instalados |

### Ocorrência durante a preparação

Minha listagem inicial omitia a pasta `.venv`, e executei `python -m venv .venv` com Python 3.12 sobre o ambiente 3.13 existente, sem verificar antes. Isso reescreveu `pyvenv.cfg`, o interpretador e os scripts de ativação, e deixou pacotes `cp313` sob Python 3.12.

Correção feita: recriação com `py -3.13 -m venv .venv` e reinstalação, com 3.13, dos 35 pacotes que eu havia adicionado. Verificado depois com `pip check`, importação dos módulos compilados, suíte de testes e execução da aplicação. O ambiente agora tem, além do que já tinha, as dependências de desenvolvimento.

## 3. Execução

Comando usado, com banco exclusivo de teste fora do projeto:

```powershell
$env:AGENDAUBS_DB = "<pasta temporária>\fase01.db"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

| Verificação | Resultado |
|---|---|
| Inicialização do servidor e do banco | OK, sem erros na partida |
| `/` e arquivos estáticos | 200 |
| `/docs` | 200 e renderizado no navegador ([tela](evidencias/telas/13-swagger.png)); depende de CDN externa |
| `/redoc` | 200 (renderização não verificada) |
| `/openapi.json` | OpenAPI 3.1.0, 41 caminhos, 48 operações |
| `/fhir/metadata` | 200 |
| Carga automática em banco vazio | OK; também executada em memória para as 168 horas de uma semana, sem falhas |

Sob uso paralelo apareceram erros `500 database is locked` (AU-04).

## 4. Bancos existentes

`agendaubs_v2.db` e o backup foram abertos somente para leitura: `integrity_check` ok, nenhuma violação de chave estrangeira, e todos os pacientes seguem o padrão sintético do seed (30/30 e 12/12).

## 5. Qualidade e manutenibilidade (análise estática)

| Aspecto | Avaliação |
|---|---|
| Separação de responsabilidades | boa em `regras.py`, `ia.py`, `auth.py`, `fhir.py`; fraca em `main.py`, que mistura infraestrutura, domínio, SQL e rotas |
| Acoplamento | importações circulares contornadas por importação tardia entre `main`, `auth`, `portal`, `seed` e `fhir`; `portal.py` chama funções de rota de `main.py` diretamente |
| Duplicação | consulta SQL de consultas em `main.py:190-197` e `fhir.py:100-105`; utilitários JavaScript repetidos nos dois HTML |
| Legibilidade | `portal.py`, `assistente.py` e `portal.html` em estilo comprimido, diferente do restante |
| Código sem efeito | `oferta` sempre `None` em `main.py:723,765`; indicador procura ação `CANCELOU`, que não é mais produzida (`main.py:858`); tabela `feedback_ia` sem uso |
| Avisos | `LogisticRegression(C=...)` obsoleto no scikit-learn 1.10, previsto para remoção na 1.14 (`ia.py:44`); `TestClient` com `httpx` obsoleto no Starlette |

Não foi executado linter, verificador de tipos nem varredura de vulnerabilidades: nenhuma dessas ferramentas está declarada no projeto.

## 6. Como reproduzir

Scripts em [evidencias/scripts/](evidencias/scripts/), saídas em [evidencias/](evidencias/) e capturas em [evidencias/telas/](evidencias/telas/). Os scripts foram escritos para rodar a partir de uma pasta temporária, com o diretório atual na raiz do projeto; copie-os para fora de `docs/` antes de executar, pois criam bancos e arquivos ao lado de si. Todos os dados são fictícios.
