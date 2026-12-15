# Baseline — Fase 05

15/12/2026. Origem `feature/hybrid-ai-optimization`, hash `9cf35f1ebb3e2f06ea1def0613f88e26a6505502`; nova branch `feature/ai-agents-orchestration`. Nenhuma alteração inicial em código; documentação desta fase criada antes da execução. Estado e hashes em [estado-inicial.json](evidencias/estado-inicial.json). Todas as branches anteriores preservadas.

Nova execução antes de alterações em `app/`, `ml/` ou `tests/`: **790 aprovados**, 12 avisos, **989,57 s**. Cobertura `app/`: **97,371015% (2963/3043)**. Total `app/` + `ml/`: **87,888707% (3222/3666)**. [Saída](evidencias/baseline.txt), [cobertura](evidencias/cobertura-baseline.json), [resumo](evidencias/baseline-resumo.json). O log parcial entrou no primeiro commit documental enquanto a suíte rodava; este registro usa o encerramento com código zero.

Comando: `.venv\Scripts\python.exe -m pytest tests -q --cov=app --cov=ml --cov-report=term-missing --cov-report=json:docs/fase-05/evidencias/cobertura-baseline.json`, capturado pelo wrapper UTF-8 já existente. Nenhum módulo novo foi criado durante a baseline, evitando a distorção da fase anterior. Sem inferência ou navegador simultâneos.

OpenAPI inicial: **54 operações**, sete leituras, FHIR somente leitura; [documento inicial](evidencias/openapi-baseline.json). Gate A histórico aprovado; Gate B do modelo insuficiente e Gate C pendente. Esses gates não são reclassificados pelo sucesso da regressão.

Somente bancos temporários nos testes. Hashes originais foram calculados por leitura, sem executar o iniciador Windows ou restaurar arquivos. O uso paralelo confirmado da fase anterior é histórico; esta fase compara com os hashes atuais de seu próprio início.
