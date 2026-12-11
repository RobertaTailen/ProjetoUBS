# Tool Registry e contratos de leitura

O registro central contém nome, descrição, entrada/saída Pydantic, categoria, perfis, operação, risco, limite, auditoria e versão. As definições são fixas; cada catálogo enviado ao provedor é uma cópia filtrada por perfil. Ferramentas de escrita não possuem função executável nesta fase.

| Nome | Entrada administrativa | Saída mínima | Limite |
|---|---|---|---|
| `consultar_vagas` | início, fim, tipo opcional, turno, unidade única, limite | início/fim e tipo de vagas realmente livres | intervalo de até 7 dias; até 10 itens |
| `consultar_meus_agendamentos` | situação futuras/histórico, limite | início, tipo e estado de consultas próprias | até 10 itens |
| `consultar_lista_espera` | limite | tipo e situação da solicitação própria | até 10; sem posição ou previsão inventada |
| `consultar_ofertas_disponiveis` | limite | início, tipo e prazo das ofertas próprias ativas | até 10; sem aceite, recusa ou reserva |
| `buscar_conhecimento` | pergunta de até 300 caracteres | trechos e fontes recuperados da FAQ existente | até 1 trecho; sem resposta se não houver correspondência |
| `consultar_indicadores` | início e fim | presenças, faltas, consultas e taxa do período | até 31 dias; sem SQL ou nomes |
| `consultar_agenda_profissional` | dia, limite | início, tipo e estado da própria agenda | até 10; sem nomes/documentos dos pacientes |

Datas ISO devem existir, início não pode superar fim e limites numéricos não aceitam strings ou booleanos. IDs arbitrários, perfil, login, código, SQL e campos desconhecidos são recusados. Unidade significa somente a instância única do MVP, sem alegar conexão com uma UBS real. Preferências não suportadas exigem esclarecimento.

As saídas têm enumerações, tipos estritos, listas limitadas e somente campos explicitamente selecionados. Não contêm token de link, CPF, CNS, telefone, nome de paciente ou identificador interno de titular. Quando o limite recorta a consulta, a resposta sinaliza que há mais resultados e orienta ao portal. O estado é um retrato no momento da leitura, sem reserva ou garantia de disponibilidade futura.
