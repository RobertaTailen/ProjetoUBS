# Relatório final — EloSaúde, Fase 06

15/12/2026 · branch `feature/mcp-integration` · origem `feature/ai-agents-orchestration`, baseline `321845068906489b4f225c4a2735d77554152022`.

## 1. Status geral

**APROVADO COM RESSALVAS**, no escopo experimental local e sintético. **Gates A e B do MCP aprovados**: infraestrutura, comunicação real, regressão, interfaces, equivalência e preservação verificadas. Gate B do modelo generativo continua insuficiente e Gate C permanece pendente. MCP opcional por stdio, desligado por padrão, sem geração ou ferramenta administrativa de escrita. Não homologado pelo SUS nem pronto para produção.

## 2. Branch e baseline

Origem limpa, seis branches anteriores registradas. Nova baseline antes das alterações ou instalação do SDK: **908 aprovados e uma falha**, 12 avisos, **818,06 s**, em 909 testes. Cobertura `app/` **97,521143% (3344/3429)**. A falha veio da fotografia real de memória num seletor simulado e passou isoladamente ainda antes das mudanças; esse teste agora injeta a fotografia, mantendo todas as asserções e a proteção real. Não apresentar a primeira rodada como 909 aprovações. [Baseline e evidências](01-baseline.md).

## 3. SDK e protocolo

SDK oficial **mcp 2.3.0 / mcp-types 2.3.0**, compatível com o Python **3.13.14** existente. Protocolo efetivamente negociado na demonstração: **2026-07-28**. Cliente e servidor usam a API v2 real; o teste de compatibilidade initialize legado é separado. Não há alegação de certificação integral ou compatibilidade com todo cliente. [Fontes, resolução e versões](03-sdk-e-protocolo.md).

## 4 a 7. Arquitetura, transporte, ferramentas e comunicação

Adaptador em `app/mcp_local/`, serviço de identidade/auditoria, proteção de banco na base da arquitetura e cliente independente em `scripts/mcp_demo_client.py`. Cliente SDK inicia outro processo Python e negocia o protocolo por pipes **stdio**, sem porta MCP. Descoberta deriva do registro imutável anterior, com schemas de entrada/saída, versão e hints de leitura. Agentes internos continuam chamando diretamente o executor anterior, sem SDK ou transporte MCP obrigatório. [C4 e ADRs 49–56](02-arquitetura-mcp.md).

Sete leituras preservadas: `consultar_vagas`, `consultar_meus_agendamentos`, `consultar_lista_espera`, `consultar_ofertas_disponiveis`, `buscar_conhecimento`, `consultar_indicadores` e `consultar_agenda_profissional`. Não há segunda implementação das regras/SQL. O cliente verifica conteúdo estruturado tipado, texto JSON equivalente e resultado direto com o mesmo banco/relógio. Quatro conexões foram abertas e os quatro subprocessos recolhidos; nenhuma geração ou chamada a LM Studio. [Catálogo](05-ferramentas-mcp.md), [cliente reproduzível](06-cliente-demonstracao.md).

## 8 e 9. Identidade, autorização e reutilização

Bootstrap cria somente fixture temporária, segredo/senhas aleatórios em memória e token pelo serviço de login existente. Assinatura, expiração, existência e perfil atual são conferidos antes da descoberta e de cada chamada. Executor repete política e adaptador resolve vínculo pelo login. Paciente acessa somente seus dados, profissional sua agenda e gerente os agregados autorizados. Não se aceita ID de paciente/profissional, login ou perfil como autorização nos argumentos. [Identidade](07-identidade-autorizacao.md).

Serviços, registro, executor, schemas, guardrails, agentes, router e recuperação institucional foram reutilizados. MCP não substitui REST, FHIR ou Function Calling; nesta fase nem depende de um modelo. O painel convencional apenas lê um resumo estrito de avaliação, sem observar a memória de processos MCP. [Integração dos agentes](09-integracao-agentes.md), [observabilidade](10-observabilidade.md).

## 10 a 12. Interoperabilidade, segurança, latência e recursos

Demonstração interna sintética: **7/7 saídas equivalentes**, **4/4 recusas esperadas**, quatro conexões/encerramentos e zero falhas inesperadas. Recusas: acesso gerencial por paciente, escrita, argumento de identidade e ferramenta inexistente. Um erro de validação foi provocado. Tabelas administrativas permaneceram iguais; a auditoria técnica é a escrita autorizada. [Bruto final](evidencias/interoperabilidade-final.json).

| Escopo | N | Média | P95 |
|---|---:|---:|---:|
| MCP, incluindo recusas | 11 | 57,69 ms | 171,03 ms |
| Leituras MCP bem-sucedidas | 7 | 65,10 ms | 171,03 ms |
| Recusas MCP esperadas | 4 | 44,74 ms | 51,00 ms |
| Leituras equivalentes diretas | 7 | 14,81 ms | 74,29 ms |
| Diferença observada por par | 7 | 50,29 ms | 96,75 ms |

Exclui bootstrap/inicialização/descoberta/encerramento. Ordem direto→MCP, aquecimento e N pequeno impedem atribuição causal ou inferência de escala. RSS fotografado em três processos: aproximadamente **166,7–166,9 MiB**, sem pico ou consumo isolado do SDK/modelo. O custo adicional inclui pipes, validação e auditoria; não é melhora de inteligência. [Metodologia e limites](11-avaliacao-interoperabilidade.md).

Proteção opt-in exige raiz temporária resolvida, marcador sintético, arquivo explícito existente e sem links múltiplos. Guarda de contexto impede fallback mesmo se todo o ambiente do ensaio for apagado. Leituras usam `mode=ro/query_only`; auditoria `mode=rw`, sem recriar arquivo ausente. Falha de auditoria impede sucesso. Limites: uma execução, cinco tentativas por sessão, prazo por chamada até 5 s, sessão até 120 s, 64 frames e 16 KiB por frame. Nenhum SQL livre, shell, recurso de arquivo, sampling ou escrita administrativa é exposto.

Revisão do prazo encontrou worker bloqueado no stdin do Windows; leitura assíncrona por disponibilidade do pipe corrigiu o encerramento com stdin ainda aberto, sem ampliar o limite. Tentativas falhas e diagnóstico foram preservados. Watchdog cooperativo não é sandbox rígida; cliente hostil que bloqueia stdout exige revisão adicional. Segurança testada não significa ausência de vulnerabilidades. Emergência não é triagem; canais e aviso de fila sem monitoramento contínuo permanecem. [Segurança](08-seguranca.md), [servidor](04-servidor-mcp.md).

## 13. Dependências

SDK opcional em `requirements-mcp.txt`, versões transitivas verificadas em `requirements-mcp.lock.txt`. **14 pacotes novos, nenhum anterior atualizado**; `pip check` sem conflitos. Pip sofreu timeout antes de qualquer instalação; wheels oficiais foram adquiridos com SHA-256 verificado e instalados pela resolução offline normal. Script PowerShell não assinado foi recusado; nenhuma política global foi alterada. Ambiente virtual não recriado, nenhum modelo baixado/carregado. [Diferenças](evidencias/dependencias-diferencas.json), [consistência](evidencias/dependencias-final.txt).

## 14 e 15. Testes e cobertura

Regressão integral: **973 aprovados (909 anteriores + 64 novos)**, **11 avisos**, **1083,21 s**, código congelado em **`b06cfe4`**. Cobertura `app/`: **97,531192% (3674/3767)**, acima dos 97,521143% iniciais; total `app/` + `ml/`: **89,761695% (4068/4532)**. Cobertura inclui subprocessos reais, sem omitir módulos opcionais. Todos os 909 testes anteriores foram preservados, com a única injeção de memória simulada descrita na baseline; nenhuma asserção foi relaxada.

Novos testes abrangem protocolo/subprocessos reais, identidade/permissões, isolamento, falhas, limites, auditoria, SDK ausente e arquitetura. Initialize legado negociou **2025-11-25**, descobriu ferramentas e executou leitura; essa evidência não substitui a medição moderna. Testes convencionais funcionam sem SDK; os testes protocolários usam a dependência opcional. [Suíte](evidencias/suite-final.txt), [cobertura](evidencias/cobertura-resumo.json), [rastreabilidade e histórico de falhas](12-testes-regressao.md).

## 16. Navegador e interface

Edge headless: **90/90 desligado**, **112/112 com agentes habilitados**, desktop e 375 px, sem exceções JavaScript. Execução posterior à suíte e sem inferência concorrente. HTTP 401/409/404 foram provocados pelo roteiro; o aviso de depreciação do auxiliar websocket anterior permanece registrado. Mesmo painel gerencial, com SDK/transporte, contagens, ferramentas, média/P95 e relatório sintético identificado por data/protocolo. Ausência de avaliação não inventa medidas; painel não monitora subprocessos ativos. Nenhum detalhe MCP novo aparece no portal do paciente. [Painel móvel](evidencias/telas-agentes/23-mcp-mobile.png).

A primeira rodada habilitada teve 111/112: cadastro convencional concluiu, mas o roteiro leu toast vazio após espera fixa. A busca/duplicidade confirmaram a persistência. Corrigida somente a automação para aguardar sucesso exato e formulário limpo pelo mesmo prazo existente; repetição integral aprovada. Aplicação e critérios não foram relaxados; rodada com falha preservada. [Histórico e resultados](12-testes-regressao.md).

## 17 e 18. Contratos e integridade

Conferência: **54 → 54 operações**, nenhuma removida/adicionada; FHIR idêntico; campos anteriores e obrigatórios preservados, somente campo gerencial opcional `mcp`. [Comparação](evidencias/contrato-comparacao.json).

Ensaios exclusivamente temporários, sem executar iniciador convencional. Conferência repetida após o navegador: **12/12 hashes originais iguais**, arquivo padrão vazio anterior também igual; nenhuma exclusão/restauração/sobrescrita. As **seis branches anteriores preservadas**. A comparação respeita o estado inicial desta fase e o uso paralelo confirmado anteriormente. Árvores `app/`, `tests/`, `ml/` e `scripts/` correspondem ao código testado. [Originais](evidencias/preservacao-final.json), [branches](evidencias/preservacao-branches.json), [código](evidencias/codigo-testado.json).

## 19 e 20. Arquivos e commits

Novos `app/mcp_local/`, `app/isolamento.py`, `app/schemas_mcp.py`, `app/servicos/mcp_local.py`, cliente, requisitos opcionais e três arquivos de testes. Alterações concentradas em acesso ao caminho do banco, campo gerencial opcional e painel existente. Documentação técnica/evidências nesta pasta; README, produto, manual e `.env.example` atualizados. Não foram redistribuídos os materiais originais. [Lista de arquivos](evidencias/arquivos-alterados.txt), reproduzível por `git diff --name-status 3218450 HEAD`.

| Commit | Escopo |
|---|---|
| `99ef3bb` | baseline, evidências iniciais e investigação das dependências |
| `b06cfe4` | adaptador stdio, cliente, isolamento, painel e testes |
| `c64a2ac` | arquitetura, requisitos, manual, riscos e resultados documentados |

Commit final de documentação/evidências identificável por `git log -1`, sem inserir seu próprio hash no arquivo. Sem push, merge ou publicação. A revisão automática da plataforma interrompeu uma tentativa por limite de uso antes da execução; retomada pelo mesmo fluxo autorizado, sem contornar controles.

## 21 e 22. Gates e riscos

**Gate A aprovado**: servidor/cliente, descoberta, autorização, segurança nos cenários testados, regressão e preservação. **Gate B experimental MCP aprovado**: interoperabilidade real medida, sete equivalências, latência/limitações documentadas e demonstração reproduzível. **Gate B do modelo isolado permanece insuficiente**; nenhum resultado de protocolo o aprova. **Gate C pendente** de avaliação independente, revisão de segurança, identidade institucional, privacidade, operação e infraestrutura.

Restrições: somente cliente/servidor próprios testados, Windows local, corpus sintético interno, watchdog cooperativo, confiança no operador/SO e credenciais efêmeras no ambiente. Não houve teste de cliente de terceiro, certificação MCP, Docker/CI/Linux, auditoria independente, conformidade HL7 oficial ou validação com usuários. Riscos anteriores de emergência, RAG lexical, privacidade e contratos legados permanecem. Sem MCP remoto, dados reais ou ferramentas de escrita. [Riscos completos](14-riscos-remanescentes.md).

## 23 e 24. Demonstração e próxima fase

[Roteiro acadêmico de três minutos e respostas](13-demonstracao-academica.md): funcionamento convencional, cliente, descoberta, vagas/FAQ, recusa, equivalência, encerramento e continuidade da aplicação. Reprodução gravada deve ser identificada como tal.

Fase 07 somente planejada: RAG lexical/semântico, Nomic local, fontes/metadados, ontologia administrativa, avaliação independente e orçamento de memória. Não carregar embeddings simultaneamente com Llama sem autorização. **Nenhuma implementação da Fase 07 foi iniciada.** [Planejamento](15-planejamento-fase-07.md).
