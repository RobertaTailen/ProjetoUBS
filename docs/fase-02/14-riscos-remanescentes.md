# Riscos remanescentes

| # | Risco | Nível | Mitigação atual | O que falta |
|---|---|---|---|---|
| R1 | Mensagem de risco à vida não reconhecida (3 de 30 no teste) | **alto** | vira tarefa para a recepção | revisão clínica, conjunto maior e independente; não usar como canal de emergência |
| R2 | Tarefa urgente depende de alguém olhar a fila | **alto** | aparece no topo; o texto não promete resposta | alerta ativo e responsável definido |
| R3 | IA avaliada só com dados sintéticos do próprio autor | alto para uso real | guarda restritiva | avaliação independente |
| R4 | Sem gestão de usuários fora da demonstração | alto para uso real | padrão seguro (não há contas) | cadastro e provedor de identidade |
| R5 | Dados em repouso sem cifra; texto livre sem prazo (AU-14) | alto para uso real | só dados fictícios | DPO, retenção, cifra |
| R6 | Link público sem limite de requisições | médio | token aleatório de 128 bits | limite por IP no servidor ou proxy |
| R7 | Tokens previsíveis em bancos carregados antes da correção | médio | só dados fictícios | recriar a base de demonstração em arquivo novo |
| R8 | SQLite, um processo; fila de login não vale entre processos | médio | 503 explícito quando ocupado | PostgreSQL antes de escalar |
| R9 | Bloqueio por tentativas usado contra um login | baixo | janela de 15 min | limitar também por origem |
| R10 | CSP com `unsafe-inline` | baixo | saída escapada | mover scripts para arquivos |
| R11 | Docker, Compose, CI, Python 3.12 e Linux não validados | médio | | executar no CI |
| R12 | Vulnerabilidades de dependências não verificadas | médio | versões registradas | rodar auditoria com autorização |
| R13 | FHIR sem validador oficial | médio | somente leitura | validador HL7 e perfis RNDS |
| R14 | Contrato OpenAPI sem esquemas de resposta (AU-18) | médio, e relevante para a Fase 03 | testes de API | `response_model` antes de Function Calling |
| R15 | Acessibilidade sem leitor de tela nem usuários | médio | ajustes de marcação | teste com usuários |

## Decisões pendentes do responsável

1. AU-25: o que fazer com a lista de espera ao agendar direto.
2. Versionar ou não `projeto-original/`.
3. Texto de "como desfazer" na confirmação automática (RNF-IA-02).
4. Prazo de retenção e base legal, com o DPO.
5. Aceitar que o cancelamento por mensagem continue exigindo o link (diverge do SRS).
6. Revisar e fazer o merge da branch.
