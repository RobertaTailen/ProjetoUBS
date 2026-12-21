# Fase 07 (nova) — Auditoria funcional, UX/UI e modernização das interfaces

Branch `feature/ux-product-experience`, criada a partir de `76750ca` (última versão validada da Fase 06). A antiga Fase 07 (RAG avançado, embeddings e ontologia) está **suspensa e arquivada** em `archive/fase-07-rag-ontology`; seus documentos continuam em `docs/fase-07/` somente nessa branch.

## Decisão estratégica

A arquitetura (REST, FHIR, ML, IA híbrida, três agentes, MCP local) já é suficiente para o escopo acadêmico. A partir daqui, toda mudança deve responder: qual problema do usuário resolve, qual perfil se beneficia, qual atividade fica mais simples, que benefício pode ser demonstrado e se é realmente necessária.

## Roadmap vigente (substitui o anterior; o histórico permanece nos documentos das fases anteriores)

| Fase | Foco |
|---|---|
| **07** | Auditoria funcional, UX/UI e modernização das interfaces *(esta)* |
| 08 | Inteligência operacional, previsão de faltas e reaproveitamento de vagas |
| 09 | Inteligência gerencial, indicadores e simulador de impacto |
| 10 | Validação integrada das jornadas dos usuários |
| 11 | Entrega acadêmica, documentação e apresentação |

Adiados sem prazo: RAG avançado, embeddings, ontologia, memória contextual, novas expansões arquiteturais. Atendimento por voz pode ser avaliado depois como opcional.

## Método

1. Subir a aplicação em loopback com banco **sintético descartável** (nunca os `.db` do projeto).
2. Percorrer as jornadas dos cinco perfis no Edge (desktop 1366×800 e celular 375×812), fotografando cada tela → `evidencias/antes/`.
3. Medir o que é mensurável (rolagem horizontal, alvos de toque < 44 px, campos sem rótulo, textos < 12/14 px, erros de console/HTTP) → `evidencias/testes/achados-antes.json`.
4. Classificar problemas P0–P3 (`03-problemas-identificados.md`), corrigir P0, P1 e P2, registrar P3 e melhorias de negócio para as fases 08+.
5. Refazer as mesmas capturas → `evidencias/depois/`; comparar; rodar regressão integral.

## Restrições respeitadas

Sem novos frameworks (HTML/CSS/JS puro), sem novos agentes, sem expandir o MCP, sem RAG/embeddings/ontologia, sem escrita autônoma pela IA, sem dados reais, sem push/merge, sem alterar o nome ou a identidade EloSaúde, sem tocar nos bancos originais.

## Ferramentas desta fase

`evidencias/scripts/nav.py` (Edge headless via DevTools, sem dependência nova) e `evidencias/scripts/auditoria.py antes|depois`.
