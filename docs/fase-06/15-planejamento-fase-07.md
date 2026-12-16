# Planejamento da Fase 07 — RAG e ontologia, sem implementação

Evolução futura: recuperação semântica local com o Nomic já existente, combinada à busca lexical atual; base institucional curada com IDs, versão, autoria, vigência, fonte e metadados. Avaliar relevância, cobertura, ausência de resposta, grounding, injeção documental e informação desatualizada em corpus independente antes de liberar.

Ontologia administrativa proposta: paciente, profissional, consulta, unidade e procedimento; relações de vínculo/autorização, oferta, disponibilidade e atendimento. Ontologia não substitui regras transacionais, permissões nem dados oficiais. Não acrescentar inferência clínica ou diagnóstico.

Considerar memória limitada: execução sequencial, limites de fragmentos/contexto e medição de RSS/CPU/latência. Não carregar embeddings simultaneamente com Llama sem autorização. Nenhum download, carregamento Nomic, banco vetorial, embedding ou ontologia executável foi implementado nesta fase.

MCP reutilizaria buscar_conhecimento e seus contratos versionados após revisão específica; não precisa conhecer implementação de índice. Agentes continuam com executor direto. Gate C, privacidade, identidade institucional e validação operacional permanecem condições próprias; aprovação experimental de protocolo não as satisfaz.

Plano de avaliação futuro: congelar código e corpus reservado antes de ler rótulos; comparar lexical, semântico e híbrido nas mesmas questões, recall/precisão de recuperação, relevância independente, taxa de respostas fundamentadas, abstensão, latência e recursos. Preservar fontes e indicar limites. Este documento é planejamento; não inicia a Fase 07.

