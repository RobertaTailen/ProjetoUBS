# Baseline da Fase 06

15/12/2026. Origem `feature/ai-agents-orchestration`, commit `3218450`, árvore inicialmente limpa. Branch de trabalho `feature/mcp-integration`; seis branches anteriores preservadas no registro inicial.

Executada antes de criar módulos ou instalar SDK: **908 aprovados e uma falha**, 12 avisos, **818,06 s**, 909 testes coletados. [Saída integral](evidencias/suite-baseline.txt). A cobertura inicial permanece no JSON original, sem arquivos MCP incluídos. A repetição isolada da falha, ainda sem alterações de código/dependências, passou em 4,03 s. Esses resultados não são apresentados como uma rodada integral de 909 aprovações.

Falha: o teste `test_rotulos_nao_alteram_selecao_ou_resposta_e_recusa_nao_e_sucesso` usa um seletor simulado, mas consultava a memória física real antes da execução. Sob pressão, o avaliador interrompeu o conjunto e retornou taxa null (nenhum caso executado), em vez do zero esperado. Foi acrescentada injeção da fotografia de memória apenas nesse teste simulado, mantendo todas as asserções e os testes específicos da proteção real de pressão/timeout. Nenhum controle da aplicação/harness foi removido. [Repetição](evidencias/baseline-rechecagem.txt).

Contrato efetivo capturado por `app.openapi()` sem lifespan/banco: 54 operações, a comparar ao final. Hashes de 12 originais e do arquivo padrão vazio anterior registrados separadamente em [estado inicial](evidencias/estado-inicial.json). Ensaios novos exigirão isolamento explícito antes da abertura do SQLite.

Dependências existentes em [JSON](evidencias/dependencias-baseline.json). Após a baseline, SDK opcional 2.3.0 e 13 transitivas adicionados, sem substituir versões anteriores: [diferenças](evidencias/dependencias-diferencas.json). Não houve inferência, execução do iniciador Windows ou atualização indiscriminada do ambiente.
