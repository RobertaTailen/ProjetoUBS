# Independência dos agentes

Fluxo interno preservado: assistente → orquestrador → agente especializado → Tool Executor → capacidade de leitura/serviços. Fluxo externo: cliente MCP → SDK/stdio → adaptador → o mesmo Tool Executor → a mesma capacidade/serviços.

Nenhum agente conhece MCP ou exige subprocesso. Não foram alterados registro dos três agentes, orquestrador, router, contratos das sete ferramentas ou matriz de permissões. O novo campo gerencial é opcional e não muda a resposta do assistente.

Testes verificam ausência de importação do SDK no domínio/serviços/agentes/rotas/FHIR, funcionamento de portal e agente com módulo MCP indisponível, descoberta filtrada, repetição de autorização, equivalência e fotografia do domínio antes/depois. Navegador e regressão abrangem modos anteriores. Desligar MCP não desliga FastAPI ou interfaces.

A única alteração em teste anterior isola uma fotografia de memória real na simulação do avaliador; conserva asserções e proteção real, conforme baseline. Não é melhoria de inteligência ou relaxamento dos gates do modelo.

