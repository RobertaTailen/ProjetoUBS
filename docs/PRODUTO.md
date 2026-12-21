# EloSaúde — produto e requisitos

Atualizado em 15/12/2026 (Fase 06 experimental). Este documento complementa, sem substituir, o SRS original *"SRS — AgendaUBS (Desafio de Férias M2)"* e o [levantamento de Viçosa](PESQUISA_VICOSA.md). **Não houve entrevista nem visita a nenhuma unidade de saúde.** Valores marcados com **H** são hipóteses.

## Diferenças em relação ao SRS original

| Assunto | SRS original (v1.1) | Este repositório (v2) |
|---|---|---|
| Nome e cenário | AgendaUBS; UBS Vila Esperança, fictícia | EloSaúde; referência à UBS Fátima, Viçosa/MG, sem parceria nem validação |
| Cancelamento por mensagem (RF-091, RN-09) | cancela sozinho com confiança ≥ 0,80 | **nunca** cancela: envia link e o paciente confirma |
| Confirmação por mensagem | confiança ≥ 0,70 | confiança ≥ 0,70 **e** guarda determinística |
| Eventos de domínio e outbox (ADR-08) | previstos como implementados | não existem; os serviços chamam funções |
| Relatório do titular, retenção de 90 dias, observabilidade clínica, limite no link público | descritos como implementados | não existem neste código |
| Treino do classificador | 187 exemplos | 217 exemplos |

O código da v1.1 descrito no SRS não está nesta pasta. A Fase 01 afirmou que SRS e ADRs não existiam; a afirmação correta é que **não estavam disponíveis na pasta analisada naquele momento**.

## Visão

Para a recepção e os pacientes de uma Unidade Básica de Saúde, o EloSaúde reduz faltas e reaproveita vagas: lembra o paciente, entende respostas simples, passa o que for duvidoso a uma pessoa e oferece a vaga liberada a quem espera. Não é prontuário, não faz triagem e não dá orientação clínica.

## Problema de negócio

Consultas agendadas terminam em falta sem aviso (**H: 28%** no cenário do SRS) enquanto há quem espere por vaga. Como contexto público, o município de Viçosa informou 21,99% de ausências em procedimentos agendados de janeiro a 1º/10/2026, o que **não** é a taxa de consultas de uma UBS.

## Partes interessadas

| Quem | Interesse | No sistema |
|---|---|---|
| Paciente | marcar sem fila e ser lembrado | portal, link do lembrete, mensagens |
| Recepção | menos telefone | agenda, cadastro, tarefas, lista de espera |
| Gerente | agenda cheia e indicadores | agendas, painel, auditoria |
| Profissional | agenda previsível | consulta da própria agenda |
| ACS | busca ativa | faltas da própria microárea |
| Secretaria de Saúde | absenteísmo da rede | indicadores |
| DPO | LGPD | auditoria; retenção e base legal pendentes |

## Metas (SMART, todas H)

- **M1:** absenteísmo de 28% para 18% em até 6 meses após uma implantação.
- **M2:** reaproveitar ao menos 60% das vagas canceladas com 24h ou mais.
- **M3:** ao menos 40% dos agendamentos por canal remoto em 6 meses.

Nenhuma meta foi medida: não há uso real. O painel calcula os indicadores sobre dados fictícios.

## Processo atual (AS-IS, hipótese da literatura)

Paciente marca presencialmente → não recebe lembrete → falta ou avisa em cima da hora → a vaga fica ociosa; a lista de espera, quando existe, é manual.

## Processo proposto (TO-BE, implementado em ambiente de teste)

1. Consulta marcada (recepção ou portal) → lembretes programados 48h e 24h antes (**não há envio real**).
2. Paciente responde:
   - presença inequívoca → confirmada;
   - ausência → recebe link; só o paciente cancela;
   - remarcação, dúvida, pergunta, contradição → tarefa para a recepção;
   - possível risco à vida → orientação (SAMU 192, CVV 188) e tarefa urgente.
3. Sem resposta até 12h antes → tarefa "ligar".
4. Cancelamento com 24h ou mais → vaga oferecida por 2h (H) ao próximo da lista.
5. Presença ou falta registrada → indicadores.

## Regras de negócio

RN-01 a RN-08 do SRS estão em vigor sem alteração (uma consulta ativa por vaga; sem duas do mesmo tipo no dia; só vaga futura; lembretes 48h/24h; sem oferta com menos de 24h; ordem por prioridade e entrada; presença/falta no horário; absenteísmo = faltas ÷ (presenças + faltas)).

Alteradas ou acrescentadas:

| ID | Regra |
|---|---|
| RN-09' | A IA apenas sugere. Só se confirma com confiança ≥ 0,70 e mensagem inteiramente afirmativa. Nunca se cancela por mensagem. |
| RN-10 | Possível emergência prevalece sobre qualquer ação administrativa e só uma pessoa encerra a tarefa urgente. |
| RN-11 | Consulta passada não se cancela: registra-se presença ou falta. |
| RN-12 | O ACS vê somente as microáreas vinculadas ao próprio login. |
| RN-13 | Cinco senhas erradas em 15 minutos bloqueiam o login pelo mesmo período. |
| RN-14 | A lista de espera pode antecipar uma consulta: o aceite de vaga equivalente anterior substitui uma única consulta futura em transação. Outros tipos permanecem na fila. |
| RN-15 | O LLM interpreta e orienta; não autoriza nem inicia escrita administrativa. |
| RN-16 | Retenção e base legal dependem do DPO; proposta de configuração não ativa exclusão automática. |

## Critérios de aceite principais

| Dado | Quando | Então |
|---|---|---|
| banco ocupado | uma gravação falha | a API responde erro, nunca sucesso |
| consulta agendada | o paciente escreve "não confirmo" | a consulta não é confirmada |
| consulta agendada | o paciente pede para não cancelar | não recebe o link de cancelamento |
| mensagem de número desconhecido | chega ao sistema | vira tarefa própria, sem misturar remetentes |
| oferta vencida | a vaga é consultada | segue para o próximo ou volta a ficar livre |
| perfil sem permissão | chama uma rota | 401 ou 403 |
| aplicação sem `AGENDAUBS_DEMO=1` | inicia | exige segredo forte e não aceita senhas de demonstração |

Os requisitos RF e RNF, com situação e testes, estão na [matriz de rastreabilidade](fase-02/13-matriz-rastreabilidade.md).

## Incremento da Fase 03: AI Core administrativo

O assistente existente recebe um núcleo opcional de interpretação local: configuração validada, contrato de provedores, adaptador LM Studio, simulador de testes, prompts versionados, saída estruturada, guardrails, fallback e telemetria. A recuperação TF-IDF e o classificador tradicional continuam funcionando. Dados do histórico pessoal são lidos pelos serviços e retornados sem envio ao modelo.

O modo padrão é desligado/sombra. Em modo assistido, a interpretação pode orientar aos formulários ou à recepção, sem realizar operações. O painel **Inteligência Artificial** exige gerente e distingue simulação, observação real e ausência de dados. Na Fase 03 nenhum modelo estava carregado; na Fase 04, Llama 3.2 1B Instruct passou por avaliação local sequencial. Geração disponível não representa adequação ou liberação: os resultados e limites estão documentados na [validação real](fase-04/02-validacao-llm-real.md).

Critérios adicionais: saída inválida ou divergente preserva agenda; indisponibilidade mantém os fluxos tradicionais; emergência precede modelos; abrir orientação não cancela; aceitar antecipação equivalente é atômico; eventos técnicos não guardam texto sensível. Requisitos RF-AI e RNF-AI, critérios e testes estão na [matriz da Fase 03](fase-03/14-matriz-rastreabilidade.md); [arquitetura e ADRs](fase-03/03-arquitetura-ai-core.md).

## Incremento da Fase 04: ferramentas de leitura restritas

Sete leituras administrativas usam os serviços existentes por um registro fixo, executor com autorização independente do modelo e adaptador com identidade do login. Entradas/saídas são estritas, resultados mínimos e limitados; leitura não altera a agenda/fila. Consultas de próxima consulta e contagem histórica anteriores continuam determinísticas. O novo fluxo envia resultados sintéticos mínimos somente ao simulador explicitamente habilitado; ferramentas com modelo real permanecem bloqueadas por gates pendentes.

Critérios: nenhum acesso a titular/profissional arbitrário; indicadores só para gerente; emergência precede ferramentas; parâmetro inválido não executa; saída não fundamentada usa fallback; até duas ferramentas distintas e prazo total; falha na auditoria não entrega sucesso. **RN-17 a RN-20** vinculam identidade ao backend, proíbem mutação por leitura, separam solicitação de autorização e mantêm o padrão desligado. [RF-T/RNF-T, critérios e rastreabilidade](fase-04/13-matriz-rastreabilidade.md), [C4 e ADRs 27–33](fase-04/03-arquitetura-ferramentas.md).

Escritas são apenas contratos de projeto com proposta, confirmação humana específica, idempotência e transação. Não existem ferramentas autônomas de escrita. A Fase 04 não implementou agentes ou MCP; os incrementos experimentais das fases 05 e 06 estão descritos abaixo. A qualidade do modelo e a avaliação independente continuam limitando a liberação. [Gates e relatório histórico](fase-04/16-relatorio-final.md).

## Incremento complementar da Fase 04: otimização híbrida

O mesmo assistente recebe uma alternativa determinística opcional, somente em demonstração local. Regras e classificador distinguem consultas conhecidas, recuperação TF-IDF retorna fontes aprovadas e o executor anterior valida as sete leituras. Datas relativas usam referência e fuso explícitos. Texto e cartões derivam dos resultados tipados, dispensando geração de apresentação. A alternativa não simula um LLM.

No harness experimental, um seletor JSON de opção enumerada pode interpretar linguagem menos direta, com candidatos autorizados do domínio. Python conserva parâmetros, autorização e execução. Não é Tool Calling nativo; não há geração ou escrita autônoma liberada no aplicativo. O padrão permanece desligado. Critérios, ADRs e C4 estão na [arquitetura complementar](fase-04-otimizacao/04-arquitetura-hibrida.md) e na [rastreabilidade](fase-04-otimizacao/11-testes-regressao.md).

Regras RN-21 a RN-24: preservar estado em ambiguidade; rejeitar filtros não representáveis; nunca usar confiança do modelo como autorização; separar métricas de regras, ML, recuperação e LLM e suas origens. A avaliação interna não substitui revisão independente nem libera agentes generativos. A infraestrutura determinística experimental da Fase 05 teve autorização própria, preservando esses gates.

## Incremento da Fase 05: agentes experimentais

Três responsabilidades administrativas fixas (agendamento, conhecimento e gestão) são coordenadas no mesmo assistente, reutilizando router, extração, sete leituras, autorização e executor. Até dois agentes distintos colaboram sequencialmente com contexto efêmero, identidade do backend, prazo único e resposta canônica com fontes. Mais componentes não demonstram melhoria por si só; a comparação usa entradas equivalentes e conclusão integral.

Desligados por padrão, agentes só são habilitados explicitamente em demonstração local sintética. Geração real permanece no harness; ferramentas de escrita não são implementadas e agentes não dependem do adaptador MCP da Fase 06. Modelo inadequado não impede execução determinística. Gate B do modelo e Gate C independente continuam separados da validação da infraestrutura.

Regras RN-25 a RN-28: autorizar todo o plano antes das leituras; limitar colaboração a dois agentes e ferramentas distintos, sem ciclos; contexto não persiste nem atravessa usuários; métricas técnicas distinguem origem e execução sem conteúdo pessoal. [Requisitos, critérios e rastreabilidade](fase-05/12-testes-regressao.md), [C4/ADRs 40–48](fase-05/02-arquitetura-agentes.md).

## Incremento da Fase 06: MCP opcional

Um adaptador stdio permite descoberta e execução das mesmas sete leituras em outro processo, sem obrigar agentes internos a usar MCP. O cliente sintético valida negociação, permissões, schemas, equivalência e encerramento, sem LLM. Padrão desligado; inicialização convencional não abre servidor MCP ou porta adicional.

RN-29: identidade vem de sessão backend válida, com perfil e vínculo revalidados; argumentos não fornecem identidade. RN-30: ensaios MCP exigem banco temporário sintético explícito, sem fallback para original. RN-31: auditoria técnica precede sucesso e falha impede entrega de dados. RN-32: interoperabilidade, modelo e avaliação independente possuem gates distintos; sem liberação remota ou escrita. [Requisitos, critérios e rastreabilidade](fase-06/12-testes-regressao.md), [C4 e ADRs 49–56](fase-06/02-arquitetura-mcp.md).

Este incremento tem autorização própria e não altera o status histórico das fases anteriores. Observabilidade mostra relatório identificado por origem, sem presumir compartilhamento de métricas entre processos. Protocolo testado não é certificação integral. A Fase 07 fica somente planejada. **Atualização (21/12/2026):** o roteiro foi redirecionado para valor ao usuário; a antiga Fase 07 (RAG avançado, embeddings, ontologia) foi suspensa e arquivada em `archive/fase-07-rag-ontology`, e a Fase 07 passou a ser a auditoria funcional e modernização UX/UI (`docs/fase-07-ux/`). Roadmap vigente: 08 inteligência operacional (previsão de faltas, reaproveitamento de vagas) · 09 inteligência gerencial e simulador de impacto · 10 validação integrada das jornadas · 11 entrega acadêmica.

## Limitações do MVP

- Ambiente local com dados fictícios; não homologado, não pronto para produção.
- Nenhuma mensagem é enviada; não há provedor de WhatsApp ou SMS.
- Sem gestão de usuários para uso fora da demonstração.
- SQLite e um único processo.
- IA avaliada apenas com mensagens sintéticas escritas pela própria equipe.
- Sem política aprovada de retenção, cifra em repouso, TLS próprio ou relatório do titular; a configuração da Fase 03 não executa exclusões.
- Sem integração com e-SUS APS ou RNDS.
