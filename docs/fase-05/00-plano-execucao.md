# Plano de execução — Fase 05

Origem: `feature/hybrid-ai-optimization`, último commit validado `9cf35f1`. Branch de trabalho solicitada: `feature/ai-agents-orchestration`.

1. Ler requisitos, relatórios, ADRs, código, contratos e evidências anteriores, incluindo T05/T10; registrar hashes e Git inicial.
2. Executar nova baseline dos 790 testes, cobertura e contratos antes de alterações em código.
3. Criar registro fixo de três agentes, contratos e contexto efêmero; reutilizar Intelligent Router, extração, Tool Registry/Executor e serviços controlados.
4. Implementar orquestração e colaboração com no máximo duas etapas sequenciais, sem ciclos/repetições, autorização em cada leitura, orçamento global, auditoria e fallback.
5. Integrar ao mesmo assistente e painel, com ativação explícita em demonstração local; não ativar geração no aplicativo.
6. Comparar fluxo anterior e orquestrado em corpus interno sintético, registrar conclusão integral além da seleção; preparar importação externa com código congelado e hash, sem presumir independência.
7. Testar segurança, isolamento, falhas e integração; executar suíte completa, inferência opcional local e navegador separadamente.
8. Conferir contratos REST/FHIR, hashes/branches e dependências; atualizar requisitos, rastreabilidade, C4/ADRs, manual e relatório; commits locais, sem push/merge.

Restrições: bancos de ensaios exclusivamente temporários; não executar o iniciador convencional; não restaurar/sobrescrever originais. Não baixar/carregar modelos, usar API externa, ferramentas de escrita, diagnóstico/prescrição/triagem, MCP ou Fase 06. Modelo preservado `llama-3.2-1b-instruct`, uma geração por processo, temperatura zero, até 128 tokens, sequencial e prazo total. Ausência de modelo não bloqueia verificações determinísticas. Gates B do modelo e C permanecem separados do êxito da infraestrutura.
