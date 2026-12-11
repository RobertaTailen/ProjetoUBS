# Estratégia de prompts

`app/ia/prompts/sistema-v1.txt` define as restrições comuns. `perfis-v1.json` contém sete finalidades com versões próprias. `prompting.py` constrói os dois papéis: sistema com instruções privilegiadas e usuário com um objeto JSON contendo mensagem e documentos explicitamente não confiáveis.

| Perfil | Versão | Técnica e finalidade |
|---|---|---|
| intenções | `intencoes-v1` | zero-shot; identificar intenção administrativa |
| agendamento | `agendamento-v1` | few-shot; interpretar interesse e orientar ao formulário |
| remarcação | `remarcacao-v1` | few-shot; identificar mudança sem cancelar a consulta |
| esclarecimento | `esclarecimento-v1` | few-shot; evitar presumir uma confirmação ambígua |
| institucional | `institucional-v1` | zero-shot com contexto recuperado e fonte |
| administrativo | `administrativo-v1` | zero-shot; navegação e limites de ação |
| humano | `humano-v1` | few-shot; encaminhar sem prometer contato imediato |

Os exemplos são de desenvolvimento e não devem ser usados como medida de qualidade. Nenhum prompt pede raciocínio interno, dados desnecessários, diagnóstico ou prescrição. Consultas, horários e informações institucionais não podem ser inventados. O modelo não afirma que executou uma operação, não revela instruções e não dispõe de ferramentas.

Delimitar contexto reduz confusão; não resolve sozinho prompt injection. Guardrails no backend recusam conteúdo inseguro e validam a resposta. Mudança de prompt exige incremento de versão, regressão, avaliação e registro da versão usada em cada evento.
