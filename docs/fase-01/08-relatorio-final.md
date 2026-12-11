# Fase 01 — Relatório final

**AgendaUBS v2.0 (EloSaúde) · 10/12/2026**

## Conclusão: APROVADO COM RESSALVAS

A baseline técnica está estabelecida: ambiente pronto, aplicação em execução, Swagger disponível e testes aprovados. Há **dois problemas críticos** (AU-01 e AU-02). Eles não impedem começar a próxima fase, desde que ela **comece por corrigi-los**; nenhuma funcionalidade de IA que execute ações deve ser construída antes disso.

| Critério de conclusão | Situação |
|---|---|
| Ambiente configurado | Atendido |
| Dependências instaladas | Atendido |
| Aplicação executando | Atendido |
| Swagger disponível | Atendido |
| Funcionalidades identificadas | Atendido |
| Testes executados | Atendido |
| Resultados documentados | Atendido |
| Riscos classificados | Atendido |
| Arquitetura compreendida | Atendido |
| Sem impedimentos críticos para a próxima fase | **Atendido só com a condição acima** |

## 1. Diagnóstico geral
Monólito FastAPI pequeno e legível, com regras de negócio testadas. Fluxos principais funcionam. Faltam robustez na gravação, segurança da IA em casos de negação e risco, controle de versão e documentação de engenharia.

## 2. Ambiente
Windows 11, `.venv` com Python 3.13.14, dependências sem conflito. Durante a preparação sobrescrevi o `.venv` existente com Python 3.12 e o restaurei ([detalhes](01-analise-tecnica.md#ocorrência-durante-a-preparação)).

## 3. Tecnologias
Python, FastAPI, SQLite, Pydantic, scikit-learn, HTML e JavaScript puros, FHIR R4, pytest, Locust; Docker e GitHub Actions declarados.

## 4. Funcionalidades validadas
Portais de paciente, recepção, profissional, gestor e ACS por API (85 verificações, mais as sondagens de IA) e por interface (44 de 45). Falha de interface: recepção não cadastra nem busca pacientes. Lembretes são simulados; WhatsApp/SMS não existe.

## 5. Testes
65 aprovados, 0 reprovados, 0 ignorados, 87,6 s. Os 2 testes FHIR antes ignorados passaram.

## 6. Cobertura
91% em `app/`; 91,42% com `ml/`. Menores: `portal.py` 80%, `assistente.py` 85%.

## 7. Problemas encontrados
28 achados: 2 críticos, 5 altos, 12 médios, 9 baixos ([lista](05-riscos-e-pendencias.md)).

## 8. Riscos de segurança
- Gravação perdida com resposta de sucesso (AU-01).
- IA confirma consulta diante de negação (AU-02).
- Mensagem de pessoa desconhecida pode sumir da fila (AU-03).
- Login paralelo causa erros 500 (AU-04).
- Segredo e contas padrão conhecidos (AU-05, AU-06).
- Pedido de ajuda grave sem orientação de emergência (AU-11).

Confirmados como corretos: ocupação concorrente de vagas, idempotência do agendamento, isolamento entre pacientes e permissões por perfil.

## 9. Aderência às aulas
Forte em Python, regras de negócio, REST e interoperabilidade. Faltam AS-IS/TO-BE, critérios de aceitação, C4, ADRs e SRS. Análise baseada nos tópicos do enunciado, sem os materiais das aulas.

## 10. Maturidade de IA
Inicial: classificador clássico com humano no circuito e recuperação lexical. Sem agentes ou memória; LLM opcional não validado com modelo real.

## 11. Arquivos criados
- `docs/fase-01/01` a `08` (os oito relatórios).
- `docs/fase-01/evidencias/`: saídas de execução, scripts de verificação, `pip_freeze.txt` e capturas de tela, só com dados fictícios.

Bancos de teste e perfis do navegador ficaram fora do projeto.

## 12. Arquivos alterados
Nenhum dos 41 arquivos de código, teste, configuração, documentação e banco que existiam no início (conferido por SHA-256 após as execuções). A pasta `.venv`, fora dessa conferência, foi alterada: interpretador e scripts regravados na restauração e dependências de desenvolvimento adicionadas.

Nenhum commit ou push: não há repositório Git.

## 13. Pendências
Auditoria de vulnerabilidades das dependências, Docker/Compose, CI, LM Studio com modelo carregado, worker periódico, acessibilidade com leitor de tela e contraste, e validação do processo com a UBS.

## 14. Recomendação para a Fase 02
**Fase 02 — Estabilização**, antes da evolução AI-Native:

1. Iniciar o Git com `.gitignore` para `.venv`, bancos e caches.
2. Fixar versões das dependências.
3. Para AU-01, AU-02, AU-03, AU-04 e AU-11: escrever o teste que falha, corrigir, rodar a suíte.
4. Tratar AU-05, AU-06 e AU-10.
5. Criar o conjunto de avaliação independente da IA.

Cada correção depende da sua aprovação. A Fase 02 não foi iniciada.
