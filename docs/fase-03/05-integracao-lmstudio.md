# Integração com LM Studio

Situação em 11/12/2026: servidor local respondeu em `127.0.0.1:1234`; `/v1/models` e `/api/v0/models` funcionam. Os modelos `qwen/qwen3-vl-4b`, `llama-3.2-1b-instruct` e o modelo de embeddings estavam `not-loaded`. Não houve geração, carregamento, download ou alteração global.

O adaptador implementado confirmou `modelo-nao-carregado` para `llama-3.2-1b-instruct` ([evidência](evidencias/lmstudio-adaptador-real.json)). **Integração real de geração pendente; nenhum modelo efetivamente utilizado.** Testes de HTTP com servidor simulado não mudam esse status.

## Operação local pelo responsável

1. No LM Studio, selecione e carregue um modelo já instalado e compatível; não é necessário baixar nada para executar os testes convencionais.
2. Ative o servidor local na área Developer e verifique o identificador da instância carregada.
3. Copie `.env.example` para `.env` e configure `AGENDAUBS_DEMO=1`, `AGENDAUBS_AI_ENABLED=1`, `AGENDAUBS_AI_PROVIDER=lmstudio`, `AGENDAUBS_AI_MODEL=<identificador>` e `AGENDAUBS_AI_MODE=sombra`.
4. Inicie a aplicação com `--env-file .env` e banco sintético separado. Verifique a aba **Inteligência Artificial** como gerente.
5. Execute `python -m ml.avaliar_ai_core --modelo-real` somente com dados sintéticos. O comando não carrega modelos. Revise resultados antes de habilitar `assistido`, que continua sem escrita.

Variáveis adicionais: `AGENDAUBS_AI_BASE_URL` (padrão `http://127.0.0.1:1234/v1`), `TIMEOUT_SECONDS=5` (0,1–30), `TEMPERATURE=0.1` (0–1), `MAX_TOKENS=512` (64–2048), todas com prefixo `AGENDAUBS_AI_`. Os aliases antigos `AGENDAUBS_LLM` e `AGENDAUBS_LLM_MODEL` são aceitos, com precedência das variáveis novas. A antiga reescrita livre foi substituída por interpretação estruturada em modo sombra por padrão.

O endereço aceita somente HTTP em `localhost`, `127.0.0.1` ou `::1`, normalizado para IP de loopback, sem credenciais, query ou fragmento. Não usa proxy do ambiente nem segue redirecionamentos. Entradas HTTP do paciente não alteram a configuração. O estado de carregamento usa `/api/v0/models`, com alternativa `/api/v1/models`; se não puder ser confirmado, não gera. `/v1/models` sozinho não comprova carregamento.

Structured Output usa `response_format` com JSON Schema em `/v1/chat/completions`, conforme a [documentação oficial do LM Studio](https://lmstudio.ai/docs/developer/openai-compat/structured-output). O [estado das instâncias carregadas](https://lmstudio.ai/docs/developer/rest/list) permite evitar carregamento implícito. Compatibilidade varia por modelo: uma resposta incompatível usa fallback, sem alegar suporte que não foi testado.
