# Relatório final — EloSaúde, Fase 02

10/12/2026 · branch `fix/critical-stabilization` · sem push, merge ou publicação.

## 1. Status

# APROVADO COM RESSALVAS

Os achados críticos e altos foram corrigidos e verificados por execução. As ressalvas impedem uso real: o detector de emergência deixa passar casos, a IA só foi avaliada com dados sintéticos do próprio autor, há dois achados médios parciais e um baixo pendente, e Docker, CI e conformidade FHIR não foram validados. **O sistema não está pronto para produção nem homologado pelo SUS.**

## 2. Subfases

| Subfase | Situação |
|---|---|
| 02.1 versionamento | concluída |
| 02.2 críticos | concluída |
| 02.3 altos | concluída |
| 02.4 funcionais e usabilidade | concluída, com as pendências do item 6 |
| 02.5 arquitetura | concluída |
| 02.6 validação | concluída, com os itens não validados do item 20 |

## 3. Críticos corrigidos

AU-01 (sucesso sem gravação) e AU-02 (confirmação com negativa).

## 4. Altos corrigidos

AU-03, AU-04, AU-05, AU-06 e AU-11 (este com risco residual: 3 de 30 mensagens de risco não reconhecidas).

## 5. Médios e baixos corrigidos

Médios (10 de 12): AU-07, 08, 09, 10, 12, 13, 15, 16, 17, 19. Baixos (8 de 9): AU-20, 21, 22, 23, 24, 26, 27, 28. Mais 4 defeitos novos encontrados na própria fase ([detalhe](05-correcoes-funcionais.md)).

## 6. Pendências

AU-14 parcial (retenção e cifra), AU-18 parcial (esquemas de resposta), AU-25 (decisão de negócio). Lista de riscos e decisões em [14-riscos-remanescentes](14-riscos-remanescentes.md).

## 7. Melhorias funcionais

Cadastro e busca de pacientes pela recepção; tarefas urgentes; indicadores de ofertas feitas e aceitas; idempotência de mensagens recebidas; ofertas vencidas liberadas sem depender do worker.

## 8. Usabilidade

Estados de carregamento, vazio e sem conexão; botões protegidos contra duplo clique; tabelas legíveis no celular; ajustes de acessibilidade. 58 de 58 verificações no navegador. Sem teste com usuários.

## 9. Arquitetura

Monólito modular em `rotas`, `servicos`, `ia`, `integracoes` e `regras`; sem ciclos; regras verificadas por teste; `main.py` reduzido a montagem. [Detalhes](07-arquitetura.md).

## 10. FHIR

Somente leitura; declaração corrigida e `Slot/{id}` legível. Validado apenas pela biblioteca (modelos R4B), **não** é conformidade R4. [Detalhes](09-validacao-fhir.md).

## 11. Avaliação da IA

| | Antes | Depois |
|---|---|---|
| Confirmações indevidas (120 mensagens) | 8 | 0 |
| Pedidos de cancelamento indevidos | 6 | 1 (0 após a revisão*) |
| Precisão das ações automáticas | 70,8% | 97,2% (100%*) |
| Encaminhadas a pessoa | 60% | 70% (70,8%*) |

\* Número de regressão, não independente. Emergência: 27/30, sem falsos alarmes. Adversarial: 23 cenários, 0 alterações e 0 vazamentos. [Detalhes](10-avaliacao-ia.md).

## 12 e 13. Testes e cobertura

65 → **324** testes, 0 falhas. Cobertura de `app/`: 91% → **95%**.

## 14. Desempenho

50 usuários por 60 s: 1.477 requisições, 0 falhas; logins com falha 9 → 0; P95 do login 5.600 → 610 ms; P95 das leituras subiu cerca de 10 ms, ainda abaixo de 40 ms.

## 15 e 16. Arquivos criados e modificados

[08-estrutura-projeto](08-estrutura-projeto.md). Lista exata: `git diff --name-status c739705`.

## 17. Dependências

Nada instalado de novo. `fastapi>=0.121`; `requirements.lock.txt` registra o ambiente verificado.

## 18. Commits

| Commit | Assunto |
|---|---|
| `c739705` | baseline (branch `main`) |
| `336955b` | AU-01 |
| `0cfebb5` | AU-02 |
| `9c3fd97` | autenticação |
| `1a5bf56` | AU-03 |
| `ff30fc7` | AU-10 |
| `67c3b8d` | AU-11 |
| `03d7e03` | médios e baixos |
| `a95cd3f` | FHIR |
| `3fa94d8` | telas |
| `fa8c0fc` | lock de dependências |
| `6939e67` | modularização |
| `e487542` | avaliação de segurança da IA |
| `db13dee` | revisão: negação de cancelamento |
| `3bb0faf` | revisão: lista de espera no FHIR |
| `e0c1ed7` | revisão: vínculo do ACS |
| `ba2ca6d` | fim de linha original |
| (último) | documentação desta entrega |

## 19. Estado do Git

Branch `fix/critical-stabilization`; `main` permanece na baseline; nenhum remoto. Único item não versionado: `projeto-original/`, de propósito. Bancos originais com o mesmo SHA-256 do início.

## 20. Limitações

- Não validados: Docker, Compose, CI, Python 3.12, Linux, ambiente limpo, vulnerabilidades de dependências, validador HL7, leitor de tela, outros navegadores, LM Studio.
- A revisão técnica foi feita pelo próprio executor, não por terceiro.
- Sem entrevista, visita ou usuário real.
- O SRS original descreve uma v1.1 que não está neste repositório ([diferenças](../PRODUTO.md)).

## 21. Recomendação para a Fase 03

Não iniciar o LLM antes de: (1) decidir como tratar os riscos R1 e R2 de emergência; (2) obter um conjunto de avaliação escrito por outra pessoa; (3) completar os esquemas de resposta da API. Depois, seguir o [plano](15-planejamento-fase-03.md), começando em modo sombra. A Fase 03 **não** foi executada.
