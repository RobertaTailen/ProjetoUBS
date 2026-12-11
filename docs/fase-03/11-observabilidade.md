# Observabilidade da IA

Cada operação gerada ou bloqueada registra provedor, modelo, versão de prompt, duração, intenção, validação/falha, fallback, bloqueio, orientação humana, origem simulada e tokens quando disponíveis. A telemetria não recebe mensagem completa, prompt montado, saída livre, credencial ou identificador de paciente.

Os agregados em memória são protegidos por trava, pertencem ao processo atual e reiniciam com ele. Contagens e média usam todos os eventos desde a partida; P95 usa até as últimas 2.048 observações, com tamanho da amostra explícito. Tokens ausentes não são inventados. Encaminhamento significa orientação para pessoa, não contato realizado nem equipe acionada.

O serviço de comunicação registra metadados do AI Core na trilha de auditoria somente de inclusão, sem texto ou resultado do histórico. A orientação urgente conserva a própria auditoria e o tratamento especial de falha no banco. Eventos técnicos de tentativas que acabam revertidas podem existir no agregado de processo, enquanto a auditoria transacional é desfeita; os dois escopos não devem ser confundidos.

## Painel gerencial

`GET /api/v1/ia/status`, `/ia/metricas` e `/ia/avaliacoes` exigem gerente. A aba **Inteligência Artificial** apresenta estado, modelo configurado, modo, contagens, tempos, prompts e relatório interno. Zero observações mostra tempo desconhecido, não latência zero. Provedor e solicitações simuladas ficam identificados. Relatório ausente apresenta indisponibilidade, sem resultados fictícios.

Não existe endpoint de escrita para mudar modelo ou configuração. A implementação não é telemetria distribuída nem monitoramento de produção; não promete retenção ou disponibilidade dos agregados após reiniciar.
