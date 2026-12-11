# Plano de execução — Fase 04

Autorização recebida em 11/12/2026. Preservar Python 3.13 e o ambiente existente. Adaptar o caminho de produto para `docs/PRODUTO.md`. Os relatórios anteriores são históricos e não serão reescritos.

1. Conferir Git, registrar hashes e executar a baseline completa antes de alterações no código.
2. Consultar os endpoints locais do LM Studio. Não há instância carregada na inspeção inicial: continuar somente com infraestrutura desabilitada e testes simulados, conforme a seção 7 do pedido. Gate B permanece bloqueado.
3. Criar `feature/ai-tool-calling` a partir de `930e19d`, preservando todas as branches existentes.
4. Implementar registro imutável, entradas/saídas Pydantic, autorização por execução, adaptador de leituras nos serviços, orçamento e auditoria. A IA recebe capacidades limitadas e não uma conexão de banco.
5. Reutilizar o assistente e o painel. Emergência precede ferramentas; escrita orienta aos formulários existentes. A resposta ao paciente será construída a partir de resultados validados, sem executar texto livre.
6. Testar seleção simulada, integração, privacidade, falhas, limites, contratos e navegador, preservando as 470 verificações de pytest anteriores. Executar a regressão completa e medir cobertura.
7. Atualizar requisitos, critérios de aceite, C4, ADRs, matriz de autorização, contratos futuros de escrita e planejamento da Fase 05. Encerrar com commits locais e relatório verificável.

Os serviços atuais de vagas expiram ofertas durante a leitura. As ferramentas deverão reutilizar uma leitura sem esse efeito: consultar disponibilidade não poderá alterar a fila nem seus registros. Auditoria técnica é a única persistência prevista nas ferramentas de leitura.

Gates: A exige infraestrutura e regressão aprovadas; B exige geração e solicitações reais de ferramentas; C exige avaliação independente e revisões. Sem C, permanecer em desenvolvimento/avaliação, com padrão desligado. Nenhuma ferramenta autônoma de escrita será implementada.

Atualização autorizada durante a execução: o usuário disponibilizou Llama 3.2 1B Instruct após relatar travamentos com Qwen. O planejamento foi preservado; o modelo principal passou a `llama-3.2-1b-instruct`, sem carregar Qwen ou baixar modelos. Validação local sequencial, uma geração simultânea por processo e sondas de menor custo, mantendo schemas, executor, permissões e bloqueios. Os resultados reais são registrados mesmo quando inadequados; geração disponível não aprova os gates automaticamente.
