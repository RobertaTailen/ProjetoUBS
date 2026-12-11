# EloSaúde — notas de implementação

O sistema utiliza uma API REST modular e SQLite. Este documento registra funcionalidades e limites técnicos do ambiente local de testes. Não há prontuário, regulação clínica ou integração real com o SUS.

| Funcionalidade | Implementação |
|---|---|
| Portal autenticado | Consultas próprias, agendamento, confirmação, cancelamento e lista de espera (`app/portal.py`) |
| Remarcação | Atualização atômica; a consulta original é preservada se a operação falhar |
| Acesso profissional | O perfil profissional consulta apenas a agenda vinculada ao usuário |
| Assistente administrativo | Navegação guiada, FAQ com fonte e recuperação TF-IDF |
| Respostas recebidas | Mensagens ambíguas ou com múltiplas consultas são encaminhadas para a recepção |
| Fluxo manual | A indisponibilidade do assistente não bloqueia os formulários de atendimento |

## IA

Classificador TF-IDF + regressão logística original preservado. A FAQ utiliza similaridade lexical TF-IDF e devolve o texto e a fonte do trecho recuperado, sem inventar disponibilidade ou autorizar operações. A geração opcional local apenas reescreve o trecho institucional em separado (`sugestao_ia` na API), não recebe a mensagem bruta e não é exibida ao paciente automaticamente. O assistente oferece navegação para os formulários; não é um agente autônomo de agendamento. O filtro clínico é uma proteção simples, não uma garantia de segurança clínica. As métricas do modelo v1 medem o classificador, não o fluxo de cancelamento revisado nem a FAQ. Reavaliar com dados independentes antes de uso real.

## Limites

Não há criação autônoma de contas de pacientes ou profissionais; os vínculos são criados pela carga de teste. WhatsApp/SMS e envio de lembretes não estão conectados a provedores reais. O worker opcional deve rodar em processo único. A integração FHIR de leitura não foi homologada com e-SUS. Não houve implantação pública, auditoria independente de segurança, avaliação formal de acessibilidade, teste de carga da versão atual ou validação com uma UBS. Não usar dados reais. As contas de teste e o modelo de autorização são destinados somente ao ambiente local. Dependentes, previsão de faltas, painel gerencial conversacional, autenticação institucional e avaliação de LLM exigem trabalho adicional e validação antes de qualquer uso real.
