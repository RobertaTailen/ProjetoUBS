# Fase 01 — Diagnóstico para a arquitetura AI-Native

Nada foi implementado. Complexidade: B (baixa), M (média), A (alta). Dependências são candidatas, a decidir na fase correspondente.

## Maturidade atual

**Inicial: ML clássico assistivo, com humano no circuito.** Há um classificador de quatro intenções, treinado a cada partida com 217 frases sintéticas, e um assistente de regras com recuperação lexical sobre 5 respostas. Não há LLM no fluxo que o usuário vê, agentes, memória nem avaliação contínua.

## Pontos de extensão

| Conceito | Situação atual | Arquivos | Dependências prováveis | Impacto arquitetural | Pré-requisitos | Riscos | Compl. |
|---|---|---|---|---|---|---|---|
| LLM | chamada opcional com URL fixa, sem exibição | `assistente.py:90-97` | cliente HTTP ou compatível OpenAI | criar um adaptador de modelo configurável | contrato, timeout, fallback, modelo carregado | alucinação, latência, dado pessoal no prompt | M |
| RAG | TF-IDF sobre 5 itens, limiar 0,23 | `assistente.py:13-18,85-89`, `knowledge/faq.json` | modelo de embeddings (há um baixado no LM Studio), índice vetorial | separar ingestão, índice e recuperação | base de conhecimento maior e curada | resposta desatualizada ou sem fonte | M |
| Function Calling | não há | serviços em `main.py:221-367`, `portal.py:47-60` | LLM com suporte a ferramentas | extrair serviços das rotas, com autorização dentro deles | AU-01, AU-18, AU-27 | ação indevida em nome de outro paciente | A |
| Agentes especializados | não há | `assistente.py`, `ia.py` | a definir | módulo de agentes sobre os serviços | Function Calling e avaliação | escopo e custo | A |
| Orquestrador | roteamento por regex e limiar | `assistente.py:81-104`, `main.py:709-765` | a definir | ponto único de roteamento | agentes definidos | decisões opacas | A |
| Servidor MCP | não há; a API e o FHIR são base | `main.py`, `fhir.py` | SDK MCP para Python | processo separado consumindo os serviços | identidade por usuário, contratos | ferramenta com privilégio excessivo | M |
| Ontologia | vocabulário implícito (estados, tipos, FHIR) | `regras.py:8-33`, `fhir.py:23-30` | opcional (RDF/OWL ou esquema próprio) | glossário e mapeamento | modelo de domínio documentado | complexidade sem uso | M |
| Memória contextual | conversa só na tela; cada pergunta é isolada | `portal.html:40-42`, tabela `mensagens` | armazenamento por sessão | estado conversacional com expiração | política de retenção (AU-14) | vazamento entre pacientes, LGPD | M |
| Guardrails | limiares, filtro clínico por regex, cancelamento com confirmação | `ia.py:26`, `assistente.py:83`, `main.py:749-752` | biblioteca ou regras próprias | camada antes e depois do modelo | corrigir AU-02 e AU-11 | falsa sensação de segurança | M |
| Human-in-the-loop | **implementado**: fila de tarefas | `main.py:341-355,768-807` | nenhuma | prioridade, contexto e retorno ao modelo | corrigir AU-03 e AU-15 | fila sobrecarregada | B |
| AI Evaluation | validação cruzada do classificador | `ml/avaliar.py`, teste ct109 | conjunto independente; ferramenta opcional | pipeline de avaliação no CI | casos de negação, risco e injeção; Git | avaliar com os próprios dados de treino | M |
| ML preditivo (faltas) | não há; histórico sintético e determinístico | `seed.py:59-78` | scikit-learn já presente | treino, versionamento e escore | dados representativos e base legal | modelo aprende o padrão artificial do seed; viés | A |
| Explainable AI | probabilidades por classe expostas | `ia.py:62-69`, `index.html:477-482` | opcional (pesos do modelo linear) | registrar motivo da decisão | definir público da explicação | explicação enganosa | B |
| IA multimodal | não há; há um modelo de visão baixado no LM Studio | — | transcrição e visão | canal de anexos | caso de uso justificado | dado clínico em imagem ou áudio | A |
| Observabilidade e auditoria de IA | ação, versão e confiança na auditoria e em `mensagens`; `feedback_ia` sem uso | `main.py:757-763`, `db.py:119-122` | logging estruturado; OpenTelemetry opcional | rastro por decisão | corrigir AU-22 | dado pessoal em log | M |

## Ordem recomendada

1. **Base confiável:** Git, versões fixas, AU-01 a AU-04 e AU-11, com testes que reproduzam cada um.
2. **Avaliação antes de LLM:** conjunto independente de frases (negação, ambiguidade, risco, injeção) rodando no CI.
3. **Serviços e contratos:** extrair a camada de serviço e completar o OpenAPI.
4. **LLM local e RAG:** adaptador, base curada, resposta com fonte.
5. **Function Calling com confirmação humana**, começando por operações de leitura.
6. Agentes, orquestrador, MCP e memória, só quando os passos anteriores justificarem.

## Princípios a preservar

- A identidade e o escopo vêm do login, nunca do texto ou do modelo.
- Operação que altera agenda exige confirmação explícita.
- O sistema funciona sem LLM.
- Dado pessoal não sai para modelo sem decisão documentada.
