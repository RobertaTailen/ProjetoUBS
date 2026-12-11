# 02.2 — AU-02: confirmação quando o paciente nega (crítico, corrigido)

## Reprodução

"não confirmo" e "confirmo que não vou" confirmavam a consulta. Testes em `tests/test_guarda.py`: **36 falharam, 39 passaram** antes da correção ([au02-red.txt](evidencias/au02-red.txt)).

## Causa

O classificador (n-gramas de caracteres) dá peso alto a "confirmo" e a ação era executada só pelo limiar de confiança.

## Correção (`0cfebb5`; ajuste `db13dee`)

Guarda determinística entre o modelo e a ação (`app/ia/guarda.py`). O modelo, os limiares e os dados de treino **não** mudaram. A guarda só restringe:

- confirma apenas se o modelo sugerir confirmar **e** a mensagem inteira for afirmativa (lista de permissão);
- negação, dúvida, condição, pergunta, contradição e símbolo desconhecido não alteram a consulta;
- "sim" solto não confirma quando há pedido ou pergunta em aberto;
- cancelamento nunca é executado por mensagem.

Os seis exemplos do pedido ("Não confirmo.", "Confirmo que não vou.", "Talvez eu consiga.", "Sim, mas preciso remarcar.", "Não quero cancelar.", "Não sei ainda.") estão nos testes obrigatórios e passam.

## Defeitos encontrados nas revisões

| Quando | Defeito | Situação |
|---|---|---|
| autorrevisão da guarda | "sim 👎" confirmava; "vou ter que cancelar" era tratado como contradição | corrigido |
| revisão técnica (02.6) | "não cancelem minha consulta", "cancela não" e "se eu cancelar perco a vaga?" recebiam o link | corrigido ([vermelho](evidencias/revisao-guarda-red.txt)) |

Os números da avaliação estão em [10-avaliacao-ia.md](10-avaliacao-ia.md).

## Efeito colateral aceito

Menos mensagens são resolvidas sem pessoa (a cobertura de confirmação caiu de 65,7% para 42,9% no conjunto separado). A troca prioriza não alterar consultas por engano.
