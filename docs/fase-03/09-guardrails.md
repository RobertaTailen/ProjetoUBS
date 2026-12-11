# Guardrails

| Fronteira | Controle | Testes |
|---|---|---|
| entrada | tamanho HTTP e interno; mensagens vazias recusadas | `test_ai_core`, `test_ai_integracao` |
| emergência | contexto e similaridade antes de classificador/LLM; orientação fixa | `test_emergencia`, `test_fase03_funcional` |
| clínica | recusa de orientação clínica e prescrição | `test_ai_integracao` |
| privacidade | vínculo do login; histórico fora do prompt; bloqueio de dados alheios e identificadores reconhecíveis | `test_ai_integracao` |
| manipulação | filtros no backend, papéis separados, documentos não confiáveis | `test_ai_core` |
| saída | JSON estrito, coerência semântica, data literal, fonte e texto permitidos | `test_ai_core` |
| execução | IA sem banco, serviço, terminal, arquivos de usuário ou ferramentas de escrita | `test_arquitetura` |
| transporte | loopback, sem proxy, redirecionamento, tool calls ou carregamento implícito | `test_ai_core` |

O código do AI Core lê somente os próprios prompts versionados e a base institucional existente. Isso não dá ao modelo ferramenta para ler arquivos: a instância do provedor recebe apenas mensagens e schema.

Não há garantia de detectar toda manipulação, dado pessoal ou expressão de risco. Conteúdo livre e nomes podem escapar de filtros. Por isso a geração fica limitada a orientações aprovadas, não autoriza operações e não deve receber dados reais. Testes sintéticos e revisão pelo próprio executor não substituem avaliação independente.
