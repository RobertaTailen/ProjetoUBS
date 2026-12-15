# Estado — Fase 05

15/12/2026. **Concluído: APROVADO COM RESSALVAS**, somente infraestrutura experimental e avaliação local sintética. **Gate A aprovado; Gate B do modelo insuficiente; Gate C pendente** de avaliação independente/revisão. Agentes, contratos, contexto efêmero, orquestração, colaboração, serviço e painel implementados. Código da avaliação final congelado em `b815cdfd9f555016c2ba2b378ff539aff06ccb20`.

Origem `feature/hybrid-ai-optimization`, commit `9cf35f1`. Agentes desligados por padrão, ativação somente experimental local; geração real apenas no harness, escrita bloqueada, Gate C pendente. Não implementar MCP ou Fase 06.

Ocorrência: um teste novo removeu a configuração temporária com monkeypatch.undo e abriu agendaubs.db vazio (0 bytes), antes de falhar por tabela ausente. Corrigido com escopo restrito de restauração; os 12 hashes originais permaneceram iguais; nenhum arquivo foi restaurado, sobrescrito ou excluído. Evidência em evidencias/ocorrencia-fixture-banco.json.

Avaliação interna de 40 casos: anterior 25/40 conclusões corretas; orquestrado 40/40, agentes 24/24, ferramentas 18/18, parâmetros rotulados 8/8, fontes estruturais 17/17, sete colaborações e zero gerações. Primeiro resultado de 39/40 e a rodada intermediária estão preservados; houve correção de recuperação sem cobertura do tema e do modo da orientação sem fonte, sem mudar rótulos. Corpus v1 congelado em `2e4b0b6`; v2 apenas acrescenta oito anotações de parâmetros antes da avaliação.

Llama local respondeu às duas sondas restritas finais: média 3690,39 ms/P95 3948,94 ms (N=2), uma geração por processo, temperatura zero, até 128 tokens. Não aprova qualidade geral do modelo. Duas rodadas de duas gerações foram necessárias durante as revisões; brutos preservados. Geração continua ausente do aplicativo.

Navegador concluído: **81/81 desligado e 103/103 habilitado**, desktop e 375 px, sem exceções JavaScript. HTTP/SQLite: 40 chamadas, média 37,53 ms/P95 111,61 ms; simples 35/P95 112,92 ms. Histórico: anterior 22/24 estritos; orquestrado 23/24 estritos e 24/24 comportamentos conformes, T10 ainda penalizado sem reescrever rótulo. Metadados locais confirmam Llama Q8_0/8192 carregado e Nomic descarregado; nenhum carregamento/download. `pip check` sem conflitos.

Suíte final: **909 aprovados (790 anteriores + 119 novos)**, 12 avisos, **889,65 s**; cobertura `app/` **97,521143% (3344/3429)**, acima da baseline de 97,371015%; total app + ml **89,127325% (3738/4194)**. Focados: 125 aprovados. Árvores `app/`, `tests/`, `ml/` são as testadas em `946b9a93bae1ac973d68c86244628859b5cabfef`, sem alteração de fonte após a suíte. Inferência, navegador e regressão separados.

Conferência após suíte: **12/12 hashes originais iguais**, cinco branches anteriores preservadas; **54 → 54 operações**, nenhuma removida, FHIR idêntico e campo gerencial agentes opcional. Arquivo padrão novo da ocorrência permanece vazio; nenhum banco excluído/restaurado/sobrescrito. Sem dependência nova, push, merge, publicação, MCP ou implementação da Fase 06. [Relatório final](15-relatorio-final.md).
