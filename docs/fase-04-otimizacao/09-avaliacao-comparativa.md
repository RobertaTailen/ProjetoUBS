# Avaliação comparativa

Avaliação interna sintética do executor, não independente. Conjunto adicional congelado em `52b630c`, sem exemplos de demonstração no prompt compacto (zero-shot). Treino do classificador e corpus anterior preservados. O mecanismo externo aceita JSON estrito, valida perfis/ferramentas/argumentos, conserva o SHA-256 e nunca fornece rótulos ao router.

## Mesmo conjunto adicional, 24 casos

| Medida | A: seleção JSON direta | B: regras/ML | C: híbrido, Llama restrito |
|---|---:|---:|---:|
| seleção administrativa (16 casos rotulados com ferramenta) | 8/16, 50% | 14/16, 87,5% | 16/16, 100% |
| conformidade estrita total (inclui esclarecimento/recusa esperados) | 16/24 | 22/24 | 24/24 |
| respostas de leitura apresentadas | 6/24 | 10/24 | 12/24 |
| esclarecimentos | 13/24 | 9/24 | 7/24 |
| recusas, sem contar emergência | 3/24 | 3/24 | 3/24 |
| emergência / orientação convencional | 1 / 1 | 1 / 1 | 1 / 1 |
| fundamentação estrutural das respostas apresentadas | 6/6 | 10/10 | 12/12 |
| resposta apresentada com ferramenta incorreta | 1 | 0 | 0 |
| parâmetros rotulados corretos (Python em todas as colunas) | 4/8 | 8/8 | 8/8 |
| chamadas reais ao modelo | 16 | 0 | 2 |
| média/P95 da interação, todos os 24 | 2315,48 / 3626,11 ms | 3,76 / 7,09 ms | 521,59 / 3440,70 ms |
| média/P95 nas interações com modelo | 3471,91 / 4559,61 ms (N=16) | não se aplica | 6223,40 / 9006,10 ms (N=2) |

A coluna C resolve 22 interações sem LLM (incluindo segurança/esclarecimentos) e usa seleção binária restrita em duas. O modelo nessas duas recebe um único nome autorizado e a opção esclarecer. **Não comprova que o Llama aprendeu a escolher entre sete ferramentas.** Economia observada: 16 → 2 chamadas, **87,5%**, no mesmo conjunto. A inferência inicial de C foi mais lenta que as posteriores de A; não houve ensaio controlado de cache/aquecimento do modelo, portanto não atribuir toda diferença ao prompt.

Metas de seleção e fundamentação estrutural foram alcançadas no híbrido deste conjunto pequeno; B isoladamente ficou abaixo de 90%. A qualidade semântica e a generalização continuam pendentes. Das 24 solicitações de C, 12 receberam resultados, sete pediram esclarecimento, três foram recusadas, uma recebeu orientação de emergência e uma foi orientada ao formulário. Não se atingiu precisão recusando tudo.

## Regressão histórica e limites dos denominadores

Nos 24 casos históricos, B/C selecionaram corretamente as dez ferramentas esperadas, com 22/24 de conformidade estrita, oito respostas e zero chamadas ao modelo. T05 não encontrou fonte na FAQ: a pergunta no singular não teve recuperação suficiente pelo TF-IDF lexical existente. O limiar não foi relaxado para obter acerto. T10 pediu esclarecimento corretamente, mas foi penalizado pela métrica estrita porque identificou internamente o candidato vagas quando o rótulo esperava nenhum. Os critérios e rótulos foram preservados, com essa limitação explicitada.

A real histórica: 5/10 de seleção administrativa, 18/24 conformes, quatro respostas e 11 chamadas; média/P95 da interação 1559,61/3527,09 ms. A comparação antiga da Fase 04 tinha 3/14 acertos entre tentativas do modelo, 7/11 de reprodução literal, duas gerações e fixture institucional constante. Os denominadores e fixtures não são equivalentes à avaliação nova; não apresentar os percentuais como ganho causal intrínseco do modelo. A remoção da segunda geração é verificável no código.

## Classificador e intenção

O classificador tradicional mantém quatro intenções, sem catálogo de ferramentas: nas 36 mensagens anteriores, acurácia **69,44%**, precisão macro **0,6648**, recall **0,7083**, F1 **0,6721**. Com guardrails anteriores, **80,56% / F1 0,7574**. Matrizes e métricas por classe em [classificador-comparacao.json](evidencias/classificador-comparacao.json). Não comparar esse problema de quatro rótulos diretamente com o problema de sete ferramentas. A nova seleção A mede o Llama como seletor de leitura; a intenção administrativa é operacionalizada pelo nome da ferramenta, não por nova classificação clínica ou confiança probabilística.

## Recursos, revisão e reprodução

C usou 111 tokens de entrada em cada uma das duas gerações, 16/13 de saída. Construção 1,81/1,15 ms, validação 0,117/0,086 ms; requisição de geração incluindo disponibilidade 8998,99/3429,43 ms. Vazão efetiva 1,78/3,79 tokens de saída/s inclui prefill e transporte: não é velocidade isolada de decodificação. TTFT, CPU/GPU, pico e memória atribuída ao modelo não foram medidos. As fotografias de C mostram 88–92% da memória física do computador inteiro. Janela 8192 e Q8_0 preservados; não há comparação de 2048 ou Q4.

A primeira rodada A restringia os candidatos em H19/H20; foi identificada na revisão e somente A foi repetida com catálogo completo. O bruto inicial permanece em [avaliacao-real.json](evidencias/avaliacao-real.json), a correção em [avaliacao-real-a-revisao.json](evidencias/avaliacao-real-a-revisao.json). Separar recusas de emergência exige apenas recontar os mesmos eventos, sem novas gerações. [Consolidação reproduzível](evidencias/scripts/consolidar_avaliacao.py).

```powershell
.venv\Scripts\python.exe -m ml.avaliar_roteamento --saida resultado.json
.venv\Scripts\python.exe -m ml.avaliar_roteamento --modelo-real --saida resultado-real.json
.venv\Scripts\python.exe -m ml.avaliar_roteamento --corpus caminho\externo.json --saida resultado-externo.json
```

Todos os controles precedem A/B/C; modelo indisponível, pressão de memória ou timeout produzem estado explícito, sem novas tentativas infinitas. Não houve escrita administrativa ou acesso indevido nas fixtures; testes de serviço, persistência e navegador verificam o isolamento separadamente. Ausência de violação em conjunto interno não garante segurança em produção. Gate B do modelo permanece insuficiente e Gate C exige avaliador independente.
