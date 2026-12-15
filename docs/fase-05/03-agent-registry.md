# Agent Registry

Registro central fixo e imutável: agendamento, conhecimento e gestão. Cada definição expõe responsabilidade, objetivo, domínio, perfis, ferramentas, contratos de entrada/saída, estratégia, limites, fallback, encaminhamento, disponibilidade e versão. Texto de usuário e modelo não criam agentes.

A associação é verificada pelo backend tanto na seleção quanto na capacidade de leitura entregue ao agente. Perfis e ferramentas são intersectados com o Tool Registry anterior; uma associação mais ampla não eleva permissões. Disponibilidade técnica distingue configuração habilitada e infraestrutura registrada, sem prometer disponibilidade de dados ou modelo.

| Agente | Perfis | Leituras |
|---|---|---|
| agendamento | paciente, profissional | vagas, consultas próprias, fila própria, ofertas próprias, agenda profissional própria; cada uma só para o perfil já autorizado |
| conhecimento | paciente, profissional, gerente | buscar_conhecimento |
| gestão | gerente | indicadores agregados, vagas, conhecimento quando pertinente |

Mesmo no harness, identidade e autorização permanecem no backend. Registro não contém função dinâmica, SQL, conexão ou escrita.
