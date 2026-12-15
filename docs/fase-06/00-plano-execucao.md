# Fase 06 — plano de execução

15/12/2026. Origem: `feature/ai-agents-orchestration`, commit `3218450`.

1. Registrar estado limpo, dependências, contratos e hashes; executar os 909 testes antes de alterar código.
2. Verificar documentação oficial e resolução do SDK estável compatível com Python 3.13; instalar somente a dependência opcional e transitivas necessárias depois da baseline.
3. Implementar adaptador MCP por stdio em pacote separado do FHIR, reutilizando registro, executor, serviços e autorização. Exigir ativação, demonstração, banco temporário explícito e sessão backend válida. Nenhum servidor HTTP.
4. Implementar cliente independente que cria exclusivamente dados sintéticos, autentica pelo serviço existente, inicia/encerra subprocesso e verifica descoberta, schemas, sete leituras e bloqueios.
5. Verificar limites de tamanho/tempo/chamadas, identidade a cada operação, auditoria antes do sucesso, falhas, isolamento e preservação. Comparar executor direto e protocolo real.
6. Evoluir painel com relatórios identificados por origem, sem presumir memória compartilhada. Executar testes focados, regressão integral e navegador em momentos separados.
7. Atualizar requisitos, critérios, rastreabilidade, C4, ADRs, manual, demonstração de três minutos, riscos e planejamento da Fase 07; conferir hashes/contratos e encerrar com commits locais.

MCP desligado por padrão; agentes internos mantêm acesso direto ao executor. Sem geração, download/carregamento de modelos, APIs externas de IA, escrita administrativa, publicação, push, merge ou implementação da Fase 07. Gate B do modelo e Gate C permanecem independentes desta validação de protocolo. Arquivo SQLite vazio anterior será preservado.

Os ensaios são internos, sintéticos e locais. O funcionamento entre cliente e servidor testados não significa certificação integral do protocolo.
