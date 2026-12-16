# Requisitos, critérios e rastreabilidade — Fase 06

Complemento versionado do SRS original, requisitos e ADRs; materiais originais e aulas permanecem preservados. Mantém funções/validação (aulas 01/02), incremento com baseline/gates/RF/RNF (03), fronteiras/segurança/arquitetura (04), contratos/REST/interoperabilidade (05). A adaptação MCP não reescreve o SRS como se suas funcionalidades históricas já existissem.

| ID | Requisito e critério de aceitação | Verificação |
|---|---|---|
| RF-MCP-01 | negociar protocolo real por stdio em subprocesso, sem porta | cliente SDK, versão obtida e PID encerrado |
| RF-MCP-02 | descobrir catálogo derivado do registro e filtrado por perfil, com schemas/hints/versão | três perfis, sete contratos e equivalência |
| RF-MCP-03 / RN-29 | identidade backend, assinatura/expiração/perfil atual/vínculo, sem IDs arbitrários | tokens, adulteração após descoberta, dois pacientes e profissional |
| RF-MCP-04 | sete leituras pelos serviços anteriores, sem mutação administrativa | comparação executor/MCP e fotografia de tabelas |
| RF-MCP-05 | mesmo painel gerencial com estado e relatório de origem explícita | autorização HTTP, ausência de medições e navegador |
| RF-MCP-06 | demonstrar erros, encerramento e independência do aplicativo | SDK ausente, portais/agente ativos e subprocessos reais |
| RNF-MCP-01 / RN-30 | banco temporário explícito e resolvido antes de abrir; falha fechada se perder ambiente | guarda de contexto, arquivo ausente, marcador/caminho/link inválidos |
| RNF-MCP-02 | limites de frame, duração, prazo, concorrência, chamadas/repetição e resultados | frames malformados/excessivos, sessão ociosa, timeout e executor anterior |
| RNF-MCP-03 / RN-31 | auditoria técnica precede sucesso e falha descarta dados | trigger sintético pelo protocolo e detalhes sem conteúdo/credenciais |
| RNF-MCP-04 | erros sanitizados, ambiente mínimo, sem SQL livre/arquivos/código/escrita | entradas adversariais, ambiente e persistência |
| RNF-MCP-05 | SDK opcional sem dependência do domínio/agentes | arquitetura AST e backend com módulo indisponível |
| RNF-MCP-06 | preservar 909 testes, 54 operações e FHIR, originais e branches | suíte integral, cobertura com subprocessos, diff/hashes |
| RNF-MCP-07 / RN-32 | separar protocolo, qualidade do modelo e avaliação independente | relatório sintético; nenhuma inferência; Gate C pendente |

Arquivos: test_mcp_server.py (adaptador, identidade, parâmetros, limites, auditoria e banco), test_mcp_security.py (caminhos, contexto, perda do ambiente, framing e segredos), test_mcp_integration.py (SDK/subprocesso real, sete equivalências, isolamento, auditoria, expiração/encerramento, independência e arquitetura). Os anteriores cobrem guardrails, resultados, domínio, agentes, REST e FHIR.

Baseline: 908 aprovados/uma falha, 12 avisos, 818,06 s; repetição isolada aprovada. Cobertura app/ 97,521143% (3344/3429). Falha dependia da fotografia real de memória em seletor simulado; apenas essa fotografia foi injetada no teste, sem alterar asserções ou proteção real. Log integral preservado.

Primeira rodada focada: 79 aprovações/duas falhas em testes novos, 59,98 s. Corrigidas a confusão entre código token-invalido e vazamento de token, e a conexão da fixture que permanecia aberta durante a simulação de banco ausente. Segunda: 82 aprovados, um aviso, 105,21 s. Novas revisões acrescentam guarda de contexto, falha de auditoria real, prazo de sessão e validação do envelope. Resultados finais serão acrescentados após execução.

A cobertura dos subprocessos é capturada pelo coverage run paralelo apenas no ambiente de testes e combinada pelo pytest-cov; a aplicação/cliente convencional não exige coverage. Nenhum módulo opcional é omitido. Inferência não é executada; navegador, medição final e suíte integral ocorrem separadamente.

O log testes-focados-final.txt é uma rodada intermediária preservada: 84 aprovados/uma falha de encerramento. A tentativa com leitura em worker e a antecipação do início do orçamento ainda falharam, conforme transporte-windows.txt e watchdog-orcamento-total.txt. Após substituir a espera de stdin por consulta cancelável de disponibilidade do pipe, **11 testes dirigidos passaram em 58,67 s**, incluindo stdin aberto, expiração, credenciais inválidas, excesso/EOF e frames malformados. Nenhum limite foi ampliado para obter aprovação. A regressão integral posterior inclui também initialize legado e as demais validações.

Dependências: **pip check sem conflitos**, [saída](evidencias/dependencias-final.txt). A instalação foi opcional e nenhuma versão anterior foi substituída.

## Regressão integral final

**973 aprovados (909 anteriores + 64 novos)**, **11 avisos**, **1083,21 s**, código `b06cfe4`. Nenhum teste anterior foi removido e nenhuma asserção anterior relaxada. O teste initialize legado negociou **2025-11-25** e executou descoberta/leitura; a demonstração principal usa o protocolo moderno **2026-07-28**. [Saída integral](evidencias/suite-final.txt).

Cobertura `app/`: **97,531192% (3674/3767)**, ante 97,521143% inicial. Total `app/` + `ml/`: **89,761695% (4068/4532)**; scripts de avaliação não integralmente acionados pela suíte não são apresentados como cobertos. Subprocessos reais incluídos; nenhum módulo opcional omitido. [Resumo](evidencias/cobertura-resumo.json), [JSON integral](evidencias/cobertura-final.json), [correspondência do código](evidencias/codigo-testado.json).

Contrato: **54 → 54 operações**, nenhuma remoção/adição, FHIR idêntico e campos obrigatórios/anteriores preservados; somente campo opcional gerencial `mcp`. Conferência por leitura: 12/12 originais e o arquivo padrão vazio anterior iguais, seis branches anteriores preservadas. Os hashes comparam o estado inicial desta fase, respeitando o uso paralelo já confirmado no histórico. [Contratos](evidencias/contrato-comparacao.json), [originais](evidencias/preservacao-final.json), [branches](evidencias/preservacao-branches.json).

## Navegador

Roteiro reutiliza os portais/agentes anteriores e acrescenta nove verificações MCP, com desktop/375 px, painel exclusivo do gerente, origem sintética, contagens/protocolo e ausência de detalhes no paciente. Modo desligado: **90/90**, sem exceções JavaScript.

Primeira rodada com agentes: **111/112**; cadastro convencional leu toast vazio após o segundo fixo do clique. A operação efetivamente persistiu: o passo seguinte recusou duplicidade e a busca encontrou o paciente. O auxiliar passou a aguardar o texto exato de sucesso e o formulário limpo pelo mesmo prazo de espera já existente. Não mudou aplicação, critério funcional ou limite. [Rodada preservada](evidencias/navegador-agentes-primeira.json), [log](evidencias/navegador-agentes-primeira.txt), [cadastro encontrado](evidencias/cadastro-agentes-primeira.png).

Repetição completa com agentes: **112/112**, sem exceções JavaScript, desktop e 375 px. O modo desligado já havia aprovado as mesmas verificações funcionais anteriores; a alteração foi somente a sincronização da automação habilitada. HTTP 401/409/404 esperados e depreciação do auxiliar websocket herdado estão registrados, sem esconder falhas. [Desligado](evidencias/navegador-desligado.json), [agentes](evidencias/navegador-agentes.json), [painel móvel](evidencias/telas-agentes/23-mcp-mobile.png). Preservação/contratos repetidos após ambos os ensaios, sem divergência.

No fechamento, arquivos textuais desta pasta foram normalizados para UTF-8/LF e sem espaços finais. Conteúdo técnico, exceções, contagens e critérios foram preservados; a normalização não altera os bancos, os materiais ou as árvores de código testadas.
