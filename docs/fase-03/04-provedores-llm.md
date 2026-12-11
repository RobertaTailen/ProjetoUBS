# Provedores de LLM

`app/ia/providers/base.py` define `ProvedorLLM`, `Disponibilidade` e `Geracao`. O contrato separa prontidão, identidade, conteúdo, tokens e origem simulada. `ConfigIA` determina timeout, temperatura e limite de tokens; a escolha está em `ia/provedor.py`, não no domínio de agendamento.

| Implementação | Uso efetivo | Limites |
|---|---|---|
| `LMStudio` | HTTP em loopback, consulta de estado e geração JSON Schema | teste real de geração pendente; modelos não são carregados automaticamente |
| `Simulado` | conteúdo e falha injetáveis em testes; opção explícita de demonstração | roteiro fixo; não representa inteligência, velocidade ou qualidade de um modelo |
| `providers/fallback.py` | devolve resposta tradicional já produzida pelo classificador/FAQ/recepção | não inventa conteúdo para ocultar falha |

O adaptador não recebe conexão de banco, terminal ou ferramentas. Provedor futuro terá de cumprir o contrato e ser explicitamente autorizado; não há integração externa implementada. O sistema funciona com geração desligada.

Falhas têm códigos fixos, como `timeout`, `erro-http`, `modelo-nao-carregado` e `resposta-invalida`. Corpos HTTP e mensagens de exceção não entram nos logs. A disponibilidade real de um modelo é distinta da presença do arquivo baixado.
