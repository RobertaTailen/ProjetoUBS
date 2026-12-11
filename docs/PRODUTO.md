# EloSaúde — produto e requisitos

Atualizado em 10/12/2026 (Fase 02). Este documento complementa, sem substituir, o SRS original *"SRS — AgendaUBS (Desafio de Férias M2)"* e o [levantamento de Viçosa](PESQUISA_VICOSA.md). **Não houve entrevista nem visita a nenhuma unidade de saúde.** Valores marcados com **H** são hipóteses.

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

## Limitações do MVP

- Ambiente local com dados fictícios; não homologado, não pronto para produção.
- Nenhuma mensagem é enviada; não há provedor de WhatsApp ou SMS.
- Sem gestão de usuários para uso fora da demonstração.
- SQLite e um único processo.
- IA avaliada apenas com mensagens sintéticas escritas pela própria equipe.
- Sem retenção, cifra em repouso, TLS próprio ou relatório do titular.
- Sem integração com e-SUS APS ou RNDS.
