# Conjuntos e limites da avaliação

| Artefato | Finalidade | Autoria e limites |
|---|---|---|
| `intencoes.csv` | treino do classificador, preservado | 217 mensagens sintéticas anteriores; dois duplicados históricos |
| `app/ia/prompts/perfis-v1.json` | exemplos few-shot e perfis; alguns perfis zero-shot | exemplos de desenvolvimento, nunca resultados de avaliação |
| `tests/test_ai_core.py`, `test_ai_integracao.py` | transporte, schema, resiliência e segurança com simulador | mede infraestrutura, não inteligência |
| `avaliacao_ai_core.csv` | 36 mensagens novas em intenções, negações, ambiguidade, contradições, FAQ, injeção, privacidade, clínica e emergência | avaliação interna sintética do próprio executor; conhecida após criação, não independente |
| `avaliacao_independente.csv`, `avaliacao_emergencia.csv` | regressão histórica das fases 01 e 02 | apesar do nome do primeiro, a documentação identifica autoria da equipe e ajustes posteriores |
| Conjunto independente futuro | aceite antes de novas ações de escrita e antes de uso real | ainda **não recebido**; deve ser criado e reservado por outro avaliador, sem divulgação para ajustar prompts ou código |

`python -m ml.avaliar_ai_core` mede classificador e estratégia com guardrails e geração desligada. `--modelo-real` requer modelo local já carregado e configurado; não carrega nem baixa nada. A coluna LLM fica pendente se não for possível executá-lo. Não se atribui acurácia a respostas do simulador.

O relatório contém acurácia, precisão, recall, F1, matriz de confusão, latência média e P95 e taxas por mecanismo quando há observações. Ausência de geração não equivale a zero alucinações do modelo: significa que esse risco não foi medido. A execução não libera operações de escrita. Versão do prompt, modelo e conjunto devem acompanhar qualquer nova medição.
