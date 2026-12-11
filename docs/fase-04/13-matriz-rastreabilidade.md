# Requisitos, regras e critérios de aceite

Complemento do SRS em `docs/PRODUTO.md`, preservando o documento original e os requisitos anteriores. Gates A/B/C distinguem implementação, validação real e liberação.

| ID | Requisito e critério de aceite | Componente | Verificação |
|---|---|---|---|
| RF-T-001 | registro fixo informa schemas, perfil, operação, risco, limite, auditoria e versão; modelo não acrescenta funções | `tools/registry` | registro imutável e cópia de catálogo |
| RF-T-002 | sete ferramentas efetivamente consultam os serviços existentes | `servicos/ferramentas_ia` | teste das sete ferramentas e fotografia do domínio |
| RF-T-003 | paciente só consulta agendamentos, fila e ofertas próprios; IDs arbitrários são recusados | executor, adaptador, `acesso` | isolamento e parâmetros extra |
| RF-T-004 | indicadores somente gerenciais e agenda somente do profissional vinculado | permissões e adaptador | matriz por perfil, troca de perfil e vínculo |
| RF-T-005 | resposta fundamentada em resultados tipados/FAQ, com fontes e estados vazios | render, flow, assistente | fonte injetada, resultado inválido, cartões e vazio |
| RF-T-006 | escrita não é executável; pedido orienta ao formulário existente | flow, registro | todas as escritas bloqueadas e navegação convencional |
| RF-T-007 | painel gerencial informa métricas e gates reais | rota/serviço/painel | 401/403, schema e navegador |
| RNF-T-001 | autenticação/identidade vêm do backend, verificadas em cada execução | rotas, executor e adaptador | perfis, autorização direta do adaptador, vínculo ausente |
| RNF-T-002 | campos extras, tipos incorretos e período inválido impedem execução | schemas/executor | casos parametrizados e JSON repetido/incompleto |
| RNF-T-003 | no máximo duas ferramentas distintas e duas gerações sequenciais; prazo total, duas interações no máximo e uma geração simultânea por processo | flow, executor, transporte e serviço | repetição, limite, timeout, progress_handler e semáforos compartilhados entre provedores |
| RNF-T-004 | entrada clínica/injeção/SQL/arquivos é bloqueada; emergência interrompe ferramentas | guardrails existentes e executor | cenários maliciosos e urgência sem alteração administrativa |
| RNF-T-005 | leituras não alteram fila, ofertas, consultas ou lembretes | snapshot e conexão somente leitura | comparação de tabelas e UPDATE acidental recusado |
| RNF-T-006 | auditoria técnica sem parâmetros ou resultados pessoais; falha não retorna sucesso | serviço e telemetria | metadados mínimos e trigger de falha sintética |
| RNF-T-007 | falha de provedor/backend/schema/prazo mantém formulários e permite orientação humana | flow e comunicação | falhas, configuração inválida e portais anteriores |
| RNF-T-008 | ferramentas desligadas por padrão e reais bloqueadas enquanto gates pendentes | config/fábrica | estado padrão e tentativa de ativar provedor real |
| RNF-T-009 | separar métricas simuladas/reais e permitir corpus externo sem alteração | avaliador | amostra real zero/null, gerações inválidas, hash e corpus estrito |
| RNF-T-010 | monólito modular, APIs e FHIR anteriores preservados | camadas existentes | arquitetura, regressão e comparação OpenAPI |

Regras novas: **RN-17**, ferramenta nunca recebe identidade/perfil do modelo; **RN-18**, ferramenta de leitura não produz mutação de domínio; **RN-19**, solicitação de ferramenta não é autorização nem confirmação de escrita; **RN-20**, gates pendentes mantêm fluxo desligado/restrito a avaliação simulada. RN-09' e RN-10 continuam: guarda tradicional conserva autorização de confirmação no webhook; emergência prevalece.

Aulas: decomposição e estruturas em funções/registro; SDLC por baseline e incrementos; requisitos com critérios e rastreabilidade; arquitetura por responsabilidades/invariantes; HTTP com autenticação, contrato e resposta após persistência. Não houve entrevista ou validação de fluxo com uma UBS.
