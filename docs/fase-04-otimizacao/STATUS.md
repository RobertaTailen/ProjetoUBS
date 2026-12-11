# Estado — otimização complementar da Fase 04

Validação técnica concluída em 11/12/2026: **APROVADO COM RESSALVAS**, somente desenvolvimento e avaliação local com dados sintéticos. A pendência sobre a alteração do banco original foi esclarecida pela confirmação de uso paralelo pelo usuário. Branch `feature/hybrid-ai-optimization`, origem `feature/ai-tool-calling`, baseline `cdfcbd3c94c75434698f666f4de6c632b06acc27`.

**790 testes aprovados**, 658 anteriores e 132 novos, 12 avisos, 878,88 s. Cobertura `app/` **97,371%**, acima da nova baseline de 97,115%; nenhum módulo novo omitido. Router, parâmetros, integração e painel implementados, padrão desligado, sem geração no aplicativo. **138 verificações focadas** após revisão e replay.

Navegador: **77/77 desligado, 91/91 ativo**. HTTP/SQLite sintético: 35 chamadas, média **27,22 ms**, P95 **31,04 ms**. Híbrido adicional: 16/16 de seleção administrativa, 24/24 comportamentos conformes, 12 respostas e duas chamadas ao modelo; redução de **87,5%** contra A. P95 com Llama: **9,01 s (N=2)**; fonte estrutural não é validação semântica independente.

**Gate A aprovado. Gate B do modelo não aprovado** (50% de seleção administrativa direta no adicional); geração restrita ao harness. **Gate C pendente** de avaliação independente e revisão. Sem escrita autônoma, agentes, MCP, produção ou implementação da Fase 05.

Ocorrências de cobertura, codificação, interrupção para corrigir filtros e revisão da comparação A estão preservadas nas evidências e em `11-testes-regressao.md`. Llama Q8_0/8192 mantido; nenhum download, carregamento, dependência nova, push ou merge. Quatro branches e 11 hashes originais preservados. O banco `agendaubs_v2.db` apresentou alteração às 14:31; integridade válida, login/processamento convencional registrados e uso paralelo confirmado pelo usuário. Arquivo atual mantido intacto, sem restauração ou sobrescrita; investigação somente leitura. A confirmação esclarece a divergência, sem afirmar igualdade com o hash inicial ou atribuição de cada alteração individual. [Confirmação](evidencias/confirmacao-uso-paralelo.json), [relatório final](14-relatorio-final.md).
