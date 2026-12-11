# Baseline verificada

Origem `feature/ai-tool-calling`, commit `cdfcbd3c94c75434698f666f4de6c632b06acc27`. Árvore inicialmente limpa; branch nova `feature/hybrid-ai-optimization`. Python 3.13.14 e ambiente virtual preservados. Os 12 hashes originais foram conferidos antes das mudanças.

Nova execução: **658 testes aprovados**, 12 avisos, 754,13 s. Cobertura dos arquivos de `app/` pertencentes ao commit inicial: **97,115% (2659/2738)**; `app/` + `ml/` originais: **86,834% (2803/3228)**. O resultado histórico da Fase 04 era 97,078%; a nova rodada cobriu uma instrução adicional.

Ocorrência: durante a execução foram criados módulos novos, sem editar os arquivos anteriores. O relatório bruto de cobertura incluiu esses arquivos ainda não testados e falhou no gate global de 80%: **77,710%**. A saída e o relatório bruto foram preservados. A recontagem em [baseline-verificada.json](evidencias/baseline-verificada.json) filtra exclusivamente os caminhos existentes no commit inicial; o [script](evidencias/scripts/conferir_baseline.py) permite reproduzi-la. Não é uma segunda execução nem substituição do resultado bruto. A suíte final deverá medir todos os arquivos novos sem esse filtro.

Baseline de desempenho/qualidade histórica: Llama Q8_0, contexto 8192, duas gerações até 256 tokens; seleção 3/14, fundamentação 7/11 e média/P95 34,69/42,22 s nas 14 interações com modelo. A memória de 85–93% é do computador todo. [Relatório anterior preservado](../fase-04/16-relatorio-final.md).
