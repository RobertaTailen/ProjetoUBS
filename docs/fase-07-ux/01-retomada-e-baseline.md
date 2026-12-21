# Retomada e baseline

## 1. Estado encontrado após a interrupção do Codex

Branch `feature/rag-ontology` (origem `76750ca`, Fase 06), com **7 commits** de 21/12/2026 e **17 arquivos modificados + 3 novos arquivos de código/documentação + 56 evidências não versionados**. Bancos (`agendaubs.db` vazio; `agendaubs_v2.db` e cópia de 10/12) estão no `.gitignore`; integridade SQLite `ok` nos dois com conteúdo, só leitura. Sem stash. Ambiente virtual Python 3.13.14, `pip check` sem conflitos, `requirements*.txt` **inalterados** desde a Fase 06 (nenhuma dependência nova). LM Studio em execução local (`127.0.0.1:1234`), sem POST/inferência nesta fase.

| Origem | O que contém |
|---|---|
| `e20b0aa`, `851ec87` | Planejamento da fase, corpus interno congelado, baseline do Codex (972/973; 1 falha) e **correção de importação tardia do scikit-learn** (não é RAG) |
| `e305b52` | Módulos `app/ia/knowledge/*` (ingestão, chunking, índice JSON, lexical, embeddings, serviço, telemetria, avaliação), `app/ia/ontology/`, 14 documentos em `knowledge/documentos/` + `ontologia.json`, integração em assistente/agentes/MCP/painel, testes `test_rag_*` |
| `7308456`, `0dc7b99`, `ab3f332`, `475cc47` | Exigência de opção explícita para embeddings reais, verificação por MCP, evidências e diagnóstico da falha intermitente |
| Não commitado | Correções em embeddings/índice/ingestão/ontologia/provedor LM Studio, `app/ia/json_seguro.py`, testes, `docs/fase-07/13` e `16`, 56 evidências |

**Situação do RAG avançado:** infraestrutura implementada e testada em subconjunto (105/105 focados); suíte integral do Codex em 1073 aprovados/1 falha intermitente **sem causa comprovada**; avaliação final inconclusiva (19/40 conclusões, 7 respostas corretas, Recall@5 21,43%, **ganho nulo da ontologia**); embeddings reais (Nomic) **nunca executados** (modelo descarregado, memória 92%); navegador e conferência final pendentes. Ou seja: parte concluída, parte incompleta, nada validado como entregue.

Não havia alterações do usuário fora do escopo do RAG: todas as modificações e arquivos novos pertencem à Fase 07 do Codex.

## 2. Trabalho arquivado

- Branch **`archive/fase-07-rag-ontology`** = `feature/rag-ontology` (`475cc47`) + commit `d181099`, que preserva o trabalho não commitado (76 arquivos, 12.914 inserções). Antes do commit: varredura de padrões de chaves (`sk-`, `ghp_`, `AKIA`, tokens JWT, blocos de chave privada) e de `password/secret/token` nos arquivos novos — só ocorrências inócuas (nomes de campos em cobertura, OpenAPI e testes sintéticos); nenhum `.db`, `.env`, chave ou dado pessoal no stage.
- `feature/rag-ontology` permanece intacta (nada foi apagado, resetado ou reescrito).
- **Como retomar:** `git switch archive/fase-07-rag-ontology`; ler `docs/fase-07/STATUS.md` e `16-relatorio-final.md`; pendências: rodada integral sem falha, avaliação semântica (B) com Nomic carregado e autorização, decisão sobre ontologia (ganho nulo na avaliação interna), navegador. Para trazer para outra branch, integrar por revisão (`git merge --no-ff` ou cherry-pick de `e305b52` em diante) e reexecutar a regressão.
- Funcionalidades arquivadas: busca lexical+semântica híbrida (RRF) sobre base curada com metadados; ingestão incremental com cache; ontologia administrativa; ferramenta `buscar_conhecimento` expandida em assistente/agentes/MCP; avaliador A/B/C/D.
- O RAG lexical e o conhecimento que **já existiam antes** da Fase 07 continuam nesta branch (`knowledge/faq.json`, agente de conhecimento, ferramenta `buscar_conhecimento` da Fase 04/05).

## 3. Baseline recuperada

`feature/ux-product-experience` criada de **`76750ca`** (`feature/mcp-integration`, 15/12/2026). Correção posterior aproveitada, com justificativa:

| Item | Decisão |
|---|---|
| `851ec87` — importação tardia do scikit-learn (3 arquivos de `app/ia`, 6 linhas) | **Aproveitada** (`b6ca761`). Não é RAG: o teste `initialize` do MCP em modo legacy estourava o prazo quando o scikit-learn era carregado na importação do módulo (falhou na baseline do Codex, mesmo isolado, e voltou a falhar sob carga na baseline desta fase). Comportamento idêntico; ganha tempo de partida |
| Demais mudanças de `app/` (conhecimento, ontologia, painel RAG, rotas, schemas) | **Não aproveitadas** (RAG) |
| Documentação da antiga Fase 07 | Fica só na branch de arquivo |

## 4. Conferência da baseline histórica (referências, não resultados novos)

| Referência histórica | Verificação nesta fase |
|---|---|
| 973 testes aprovados | Execução integral em `76750ca`: **971 aprovados + 2 falhas de timeout do `initialize` do MCP** (`evidencias/testes/suite-baseline.txt`), com 28 min de duração e navegador rodando em paralelo; as duas **passam isoladas** (2 passed, 43 s). Total coletado 973 = histórico |
| Cobertura 97,53% | 97,56% (3675/3767) na mesma execução (`cobertura-baseline.json`) |
| 54 operações REST | **54** (contadas no OpenAPI gerado) |
| 3 agentes + orquestrador, 7 ferramentas de leitura | 3 módulos de agente (conhecimento, gestão, agendamento) + `orchestration/`; **7** definições no registro |
| MCP local funcional | Testes de integração MCP aprovados (isolados) |
| 90/90 e 112/112 verificações de navegador | **Não reexecutadas**: aqueles roteiros dependem do HTML anterior. Substituídas por 176 verificações novas (`12-testes-usabilidade.md`) |
| FHIR, ML, IA híbrida | Cobertos pelos testes da suíte |
