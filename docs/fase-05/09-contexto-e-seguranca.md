# Contexto e segurança

Contexto limitado à solicitação: identidade autenticada construída pelo serviço, perfil, identificador técnico novo, relógio explícito, prazo monotônico global, estado, agente/domínio/intenção, parâmetros validados e resultados mínimos por etapa. Nenhuma memória entre turnos ou usuários.

Entrada de paciente nunca fornece identidade, perfil, agente ou permissões. Cada etapa revalida registro, associação e Tool Registry; adaptador repete autorização e resolve vínculo. Somente capacidade de leitura, sem banco/SQL livre/arquivos/terminal nos agentes. Executor valida parâmetros e resultados, quantidade, conteúdo e prazo.

Emergência precede agentes e mantém SAMU 192, CVV 188 e informação de que a fila não é monitorada continuamente. O serviço anterior registra tarefa urgente quando possível, sem afirmar acionamento imediato. Detector não é triagem nem garantia.

Auditoria técnica é obrigatória antes da resposta de sucesso; falha não pode entregar dados. Não registrar pergunta, argumentos, identificadores de paciente, resultados, credenciais ou raciocínio privado em telemetria. Agregados separados por origem; fluxo visual só contém códigos e nomes técnicos fixos.
