# Fase 01 — Aderência ao Módulo 2

**Base da análise:** os materiais das aulas não estão no projeto. A avaliação usa apenas os tópicos listados no enunciado da Fase 01.

Legenda: Atende · Parcial · Não atende.

## Aula 01 — Pensamento computacional e Python

| Tópico | Avaliação | Evidência |
|---|---|---|
| Algoritmos | Atende | geração de vagas (`regras.py:94-103`), fila de oferta (`main.py:282-312`) |
| Variáveis e operadores | Atende | cálculo de taxas e custos (`regras.py:68-77`, `negocio/business_case.py`) |
| Condicionais | Atende | máquina de estados e roteamento da IA (`main.py:724-756`) |
| Repetição | Atende | `while` em `gerar_vagas`, `for` em lembretes e seed |

## Aula 02 — Python

| Tópico | Avaliação | Evidência |
|---|---|---|
| Funções | Atende | regras puras e serviços de domínio |
| Estruturas de dados | Atende | dicionários, conjuntos (`TRANSICOES`), listas, tuplas, dataclass |
| Organização e reutilização | Parcial | bom em `regras.py`; `main.py` concentrado e SQL duplicado (AU-27) |

## Aula 03 — Engenharia de software

| Tópico | Avaliação | Evidência |
|---|---|---|
| SDLC | Parcial | há testes, CI declarado e documentação; sem Git, sem registro de iterações |
| Requisitos funcionais | Parcial | códigos RF no código e nos testes; documento SRS ausente |
| Requisitos não funcionais | Parcial | códigos RNF e teste de carga; sem especificação |
| Regras de negócio | Atende | RN-01 a RN-08 implementadas e testadas |
| Processos AS-IS e TO-BE | Não atende | nenhum documento ou diagrama; `PESQUISA_VICOSA.md` dá contexto, não o processo |
| Rastreabilidade | Parcial | testes citam requisitos; sem matriz nem documento de origem |
| Critérios de aceitação | Não atende | não documentados |

## Aula 04 — Arquitetura de software

| Tópico | Avaliação | Evidência |
|---|---|---|
| Modularização | Parcial | 10 módulos; núcleo concentrado |
| Separação de responsabilidades | Parcial | regras e IA separadas; rotas, serviços e SQL juntos |
| Arquitetura em camadas | Parcial | camadas implícitas, sem repositório ou camada de serviço |
| Diagramas C4 | Não atende | nenhum |
| ADRs | Não atende | ADR-05 e ADR-07 citados no código, sem os documentos |
| Segurança | Parcial | autenticação, perfis e auditoria; achados AU-01 a AU-14 |
| Interoperabilidade | Atende | OpenAPI, RFC 9457, fachada FHIR R4 |

## Aula 05 — Aplicações e APIs

| Tópico | Avaliação | Evidência |
|---|---|---|
| HTTP e REST | Atende | recursos versionados em `/api/v1` |
| Endpoints e métodos | Atende | 48 operações; ações modeladas como sub-recursos `POST` |
| Códigos de status | Atende, com ressalvas | 201, 200, 401, 403, 404, 409, 422 coerentes; aceite 200 no portal e 201 na equipe; 500 sob concorrência |
| Contratos | Parcial | entradas tipadas; saídas sem esquema (AU-18) |
| OpenAPI | Parcial | 3.1 gerado, sem respostas, erros e segurança |
| Integração | Parcial | FHIR de leitura e webhook simulado |

## Itens para completar a aderência

1. SRS com requisitos, regras e critérios de aceitação.
2. Processos AS-IS e TO-BE, marcando o AS-IS como hipótese até validação com a UBS.
3. Diagramas C4 (contexto e contêineres).
4. ADRs, começando pelos já citados (FHIR e humano no circuito).
5. Matriz requisito × código × teste.

Não registrar entrevistas ou visitas que não aconteceram.
