# Fase 02 — Plano de execução

Branch: `fix/critical-stabilization`. Sem push, sem merge, sem publicação. `.venv` (Python 3.13.14) preservado.

| Subfase | Conteúdo | Critério para avançar |
|---|---|---|
| 02.1 | Git local, `.gitignore`, baseline | baseline registrada |
| 02.2 | AU-01 (persistência) e AU-02 (guarda da IA) | falha reproduzida, correção comprovada, regressão verde |
| 02.3 | Altos: AU-03, 04, 05, 06, 11. Também o AU-10 (médio no relatório, citado no pedido) | altos corrigidos ou declarados bloqueadores |
| 02.4 | Médios e baixos compatíveis com a estabilização; telas | testes verdes |
| 02.5 | Modularização por contexto (nomes do ADR-08 do SRS), pacote de IA | contrato OpenAPI preservado, testes verdes |
| 02.6 | Validação completa e revisão final | metas de qualidade conferidas por execução |

Método por correção: teste que falha → causa → correção mínima → teste que passa → regressão → commit local.

Entram como decisão do responsável, e não como correção automática: AU-25 (regra de negócio sobre a lista de espera), retenção e cifra de dados do AU-14 (dependem de DPO) e o que exigir Docker ou serviço externo não disponível.
