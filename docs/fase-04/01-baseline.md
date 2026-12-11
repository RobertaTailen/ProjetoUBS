# Baseline — Fase 04

11/12/2026. Origem `feature/ai-core-llm`, hash completo `930e19d2b635dd30d680aca4cb69ba5720eeb0ec`. Árvore inicialmente limpa; a pasta desta fase foi criada pelo executor durante a medição. Branch de trabalho: `feature/ai-tool-calling`, criada desse commit após a baseline.

Antes de qualquer alteração em `app/` ou nos testes: **470 testes aprovados**, 12 avisos, **1212,17 s**. Cobertura de `app/`: **96,713%** (2001/2069 instruções); combinada `app/` e `ml/`: **86,612%**. [Saída](evidencias/baseline.txt), [cobertura](evidencias/cobertura-baseline.json), [estado inicial e hashes](evidencias/estado-inicial.json).

```powershell
.venv\Scripts\python.exe -X utf8 -m pytest -q --cov=app --cov=ml --cov-fail-under=80 --cov-report=term-missing --cov-report=json:docs/fase-04/evidencias/cobertura-baseline.json
```

Ambiente virtual Python 3.13 existente, não recriado. Bancos originais não usados pelos testes: fixtures apontam para arquivos temporários sintéticos. Nenhuma dependência instalada nesta fase. Preservar `main`, `fix/critical-stabilization` e `feature/ai-core-llm`, além dos bancos, originais e aulas.

Leitura/reanálise dos relatórios das fases 01–03, SRS complementar em `docs/PRODUTO.md`, README, código, testes, contratos, arquitetura, histórico Git e materiais do Módulo 2 disponíveis em `formacao/`. Os materiais permanecem ignorados e não são redistribuídos. Pontos relevantes: decomposição, funções e estruturas Python, SDLC incremental, invariantes, serviços, autorização HTTP, contratos e auditoria. Os achados históricos de ausência de materiais ou Git descrevem fases anteriores.

Referências históricas, distintas desta nova medição: 69/69 verificações de navegador, 52 operações OpenAPI, 30/30 riscos reconhecidos e nenhum modelo generativo utilizado. A comparação posterior de contrato e as novas verificações de navegador estão registradas em [testes e regressão](12-testes-regressao.md).
