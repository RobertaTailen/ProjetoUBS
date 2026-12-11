# EloSaúde — notas de implementação

O sistema utiliza uma API REST modular e SQLite. Este documento registra funcionalidades e limites técnicos do ambiente local de testes. Não há prontuário, regulação clínica ou integração real com o SUS.

| Funcionalidade | Implementação |
|---|---|
| Portal autenticado | Consultas próprias, agendamento, confirmação, cancelamento e lista de espera (`app/rotas/portal.py`) |
| Remarcação | Atualização atômica; a consulta original é preservada se a operação falhar |
| Acesso profissional | O perfil profissional consulta apenas a agenda vinculada ao usuário |
| Assistente administrativo | Navegação guiada, FAQ com fonte e recuperação TF-IDF |
| Respostas recebidas | Mensagens ambíguas ou com múltiplas consultas são encaminhadas para a recepção |
| Fluxo manual | A indisponibilidade do assistente não bloqueia os formulários de atendimento |

## IA

Classificador TF-IDF + regressão logística original preservado. A FAQ utiliza similaridade lexical TF-IDF e devolve texto e fonte, sem inventar disponibilidade ou autorizar operações. Desde a Fase 03, o AI Core opcional usa prompts versionados, interpretação estruturada, guardrails e fallback. A antiga reescrita livre foi substituída; geração é desligada por padrão e o modo sombra preserva a resposta tradicional. No modo assistido, o modelo orienta para formulários ou recepção e não escreve na agenda. Perguntas e resultados do histórico pessoal são respondidos pelos serviços antes de qualquer envio ao modelo.

O servidor LM Studio foi encontrado, mas os modelos estavam descarregados; geração real permanece pendente. Simulador valida infraestrutura, sem métricas de inteligência atribuídas ao modelo. Emergência precede modelos e não representa triagem clínica. A avaliação é interna e sintética; revisão clínica e avaliação independente continuam necessárias. [Relatório da Fase 03](fase-03/17-relatorio-final.md).

## Limites

Não há criação autônoma de contas de pacientes ou profissionais; os vínculos são criados pela carga de teste. WhatsApp/SMS e envio de lembretes não estão conectados a provedores reais. O worker opcional deve rodar em processo único. A integração FHIR de leitura não foi homologada com e-SUS. Não houve implantação pública, auditoria independente de segurança, avaliação formal de acessibilidade, teste de carga da versão atual ou validação com uma UBS. Não usar dados reais. As contas de teste e o modelo de autorização são destinados somente ao ambiente local. Dependentes, previsão de faltas, painel gerencial conversacional, autenticação institucional e avaliação de LLM exigem trabalho adicional e validação antes de qualquer uso real.
