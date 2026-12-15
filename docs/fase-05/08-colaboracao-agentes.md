# Colaboração controlada

O orquestrador decompõe explicitamente pedidos curtos em até duas partes, identifica responsabilidades distintas e valida todo o plano antes das leituras. Cada agente recebe somente sua parte e a mesma capacidade de identidade, perfil e prazo; não recebe a pergunta ou resultados pessoais do outro.

Não há chamadas recursivas entre agentes. Duas solicitações ao mesmo agente, repetições ou mais de duas partes exigem pedidos separados. O executor mantém conjunto global de ferramentas já usadas para impedir repetição. Guardrails e emergência examinam a mensagem completa antes da decomposição.

A consolidação preserva fontes e cartões de cada etapa. Uma parte sem fonte ou parâmetros suficientes deve permanecer explícita; não chamar a interação inteira de concluída quando só uma parte foi respondida. Falha de segurança ou autorização impede entrega de dados parciais.
