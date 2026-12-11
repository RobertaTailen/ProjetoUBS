# Testes e regressão

Baseline medida antes das alterações: 470 aprovados, 12 avisos, `app/` 96,713%, 1212,17 s. Nenhum teste anterior foi removido ou teve asserção relaxada nesta fase. A matriz de persistência foi ampliada para a nova rota, mantendo seus critérios.

| Grupo novo | Verificações |
|---|---|
| `test_tools_core.py` | 145: registro, matriz por perfil, entradas/saídas, identidade proibida, limites, injeção, conhecimento, emergência, escrita recusada, resiliência, prazo, métricas, tokens, protocolos HTTP nativo/estruturado e saída final |
| `test_tools_integracao.py` | 21: sete serviços, ausência de mutação, isolamento, escopo do login, query_only, interrupção de SELECT, ofertas vencidas, taxa sem denominador, auditoria, gates, semáforo, rotas e leituras históricas |
| `test_tools_avaliacao.py` | 15: simulador sem métricas de inteligência, ausência de modelo/geração, conjunto externo, seleção exata e falhas não creditadas como acerto/fundamentação |
| `test_llm_concorrencia.py` | 4: uma geração entre interpretação/ferramentas, liberação após falha, GET sem ocupar vaga e orçamento de avaliação limitado |
| `test_persistencia.py` ampliado | 3 cenários adicionais para `/assistente`: persistência normal da auditoria, falha de COMMIT sob leitor e bloqueio por outro escritor |
| arquitetura existente | 6: IA/rotas sem SQL ou banco, serviços sem HTTP e ausência de ciclos |

Execução incremental inicial: **183 aprovados**, 2 avisos, 58,42 s. [Saída](evidencias/ferramentas-revisao.txt). Após a troca autorizada de modelo e a correção de metodologia, a revisão específica teve **25 aprovados**, 9,10 s ([saída](evidencias/revisao-llama-metodologia.txt)). Regressão final: **658 aprovados**, 12 avisos, **1571,12 s**, com **188 testes novos e 470 anteriores**. [Suíte completa](evidencias/suite-final.txt).

Cobertura de `app/`: **97,078% (2658/2738 instruções)**, acima da baseline de 96,713%. Total `app/` + `ml/`: **86,803% (2802/3228)**. O harness opcional de validação real foi executado separadamente, fora da medição de pytest; seus resultados não são somados artificialmente à cobertura. [JSON completo](evidencias/cobertura-final.json), [resumo medido](evidencias/resumo-final.json). Gate A aprovado para a infraestrutura; isso não aprova a qualidade do modelo nem libera ferramentas.

As sete leituras foram comparadas a uma fotografia de todas as tabelas de negócio do banco sintético: nenhuma alteração; somente a trilha técnica pode receber novas linhas. Uma tentativa acidental de UPDATE pelo adaptador falha na conexão `mode=ro`/`query_only`. Falha na auditoria impede resposta de sucesso. Uma consulta recursiva longa é interrompida pelo prazo do SQLite. Não são ensaios de falha de energia ou de hardware.

Os testes convencionais não exigem LM Studio. Transporte usa servidor HTTP em loopback controlado, com envelopes explicitamente simulados; geração real opcional pertence ao harness e não aprova integração sem modelo. O provedor simulado não é usado para estimar inteligência ou latência real.

Roteiros de navegador em [scripts](evidencias/scripts/executar_navegador.py), com dois modos: padrão desligado e `--simulado`. Cada execução usa servidor, banco sintético e perfil Edge próprios em pasta temporária. Mantêm os cenários anteriores e acrescentam painel de ferramentas, cartões, estado vazio, fontes, processamento, teclado e uso do mesmo assistente pelo profissional. Rodadas aprovadas: **74/74 desligado** e **89/89 simulado**, incluindo cartões/registro em 375 px e resultados reais do harness separados dos contadores do aplicativo. A rodada de 88/88 anterior à ampliação do resumo também foi preservada. Nenhuma exceção JavaScript; os HTTP 401, 409 e 404 observados correspondem aos cenários deliberados de senha incorreta, CNS duplicado e link inexistente. [Desligado](evidencias/navegador-desligado.json), [simulado](evidencias/navegador-simulado.json), [cartões desktop](evidencias/telas-simulado/16-cartoes-consultas.png), [cartões móveis](evidencias/telas-simulado/17-cartoes-mobile.png) e [registro móvel](evidencias/telas-simulado/18-ferramentas-mobile.png).

## Falhas observadas e investigação

A primeira suíte completa teve **643 aprovados, 2 falhas e 2 erros** em 1405,41 s ([registro preservado](evidencias/suite-primeira.txt)). Uma falha era concreta: `/assistente` não estava na matriz que exige cobertura de todos os POST. A correção acrescenta um cenário à preparação parametrizada, exercitando as três verificações de transação existentes, sem mudar suas asserções nem classificar a nova rota como exceção.

O teste legado `test_envelope_invalido[sem-choices]` recebeu `timeout` antes de validar o envelope, num transporte de teste com prazo de 150 ms; seus seis casos passaram isoladamente, sem alteração ([diagnóstico](evidencias/diagnostico-envelopes.txt)). Dois erros foram no setup: Uvicorn não ficou pronto dentro de 30 s. A primeira execução dos cenários novos também teve um ReadTimeout do cliente, embora o servidor tenha registrado resposta 200 posteriormente. Uma rodada adicional de navegador falhou em esperar o diálogo de remarcação e terminou com timeout de 30 s da captura DevTools; a execução parcial foi preservada ([registro](evidencias/navegador-capturas-falha.txt)).

Repetição isolada após a ampliação: **4 aprovados**, 79 não selecionados, 18,58 s ([registro](evidencias/persistencia-assistente.txt)). Verifica a matriz completa de rotas e os três cenários novos sem alterar asserções ou prazos.

A primeira rodada ampliada de navegador concluiu **87/88**, com os cartões e as verificações móveis aprovados, mas sem capturar o aviso de senha incorreta. O roteiro verificava esse aviso após uma pausa fixa de um segundo. Foi ajustado para aguardar a condição de texto usando o helper de espera de oito segundos já existente, mantendo a exigência da mensagem e sem alterar a aplicação. A rodada anterior está preservada em [registro](evidencias/navegador-espera-login.json).

Durante essas falhas, a medição do sistema mostrou **98% da memória física em uso, 158 MiB disponíveis de 8048 MiB** ([medição](evidencias/recursos-diagnostico.json)). Pressão de recursos é uma explicação plausível, sem isolamento causal de cada ocorrência. A sondagem posterior não encontrou processos Edge com os perfis temporários desta fase. As verificações são repetidas em sequência, sem alterar timeouts ou asserções dos testes para ocultar as falhas. Esta medição não representa consumo de inferência: ainda não havia ocorrido geração real naquele momento.

A rodada intermediária de 650 foi interrompida ao receber a orientação do usuário de priorizar Llama e limitar gerações a uma; avançava sem falhas reportadas até 33%, mas **não é uma suíte aprovada** ([registro parcial](evidencias/suite-interrompida-troca-modelo.txt)). O limite de transporte e os testes de metodologia posteriores exigem a nova execução completa. Nenhuma geração real, navegador ou avaliação pesada ocorre em paralelo com essa rodada final.

As falhas reais de Llama são resultados da avaliação, não falhas ocultadas por pytest: quatro timeouts e uma saída contraditória no contrato amplo; interpretação/fundamentação inadequadas mesmo em sondas curtas. Os testes convencionais verificam que entradas/saídas inválidas são recusadas e que o fallback preserva os fluxos, sem considerar o modelo aprovado.

Não executados: Docker/CI/Linux, Locust, dispositivos reais, leitor de tela, validação oficial HL7 e teste com usuários. Os avisos de Starlette/HTTPX e scikit-learn são preexistentes; nenhuma dependência foi instalada ou trocada para silenciá-los.
