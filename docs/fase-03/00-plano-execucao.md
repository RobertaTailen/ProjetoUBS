# Fase 03 — Plano de execução

Autorização: solicitação completa recebida em 11/12/2026. Adaptar o AI Core ao pacote existente `app/ia`, preservando a separação de camadas.

1. Registrar Git, hashes dos bancos e baseline com cobertura; criar `feature/ai-core-llm` a partir da Fase 02 validada.
2. Corrigir segurança residual, antecipação transacional de consultas, instruções de confirmação e configuração extensível de privacidade.
3. Implementar configuração, contratos, prompts versionados, adaptador LM Studio local, simulador, fallback e limites de execução.
4. Integrar interpretação administrativa ao assistente existente, recuperação institucional e guardrails; manter geração sem autorização para escrita.
5. Registrar eventos técnicos sem mensagens ou identificadores, disponibilizar agregados e painel exclusivo do gerente.
6. Avaliar com dados sintéticos internos, testar resiliência, autorização, privacidade, regressão e navegador; comparar apenas mecanismos efetivamente executados.
7. Documentar requisitos, critérios, ADRs, arquitetura, riscos e planejamento da Fase 04; concluir com commits locais e relatório verificável.

Critérios: preservar funcionalidades e bancos; zero operações de escrita iniciadas pelo LLM; orientação urgente independente dele; falha fechada para saída inválida; funcionamento com IA desligada. Buscar cobertura de `app/` igual ou superior à baseline, sem reduzir as verificações anteriores.

A integração real depende de modelo já carregado pelo responsável. A consulta inicial a `http://127.0.0.1:1234/api/v0/models` respondeu, mas os três modelos estavam em `not-loaded`. Conforme a solicitação, não carregar nem alterar modelos; prosseguir com simulador e testes de transporte e classificar geração real como pendente.
