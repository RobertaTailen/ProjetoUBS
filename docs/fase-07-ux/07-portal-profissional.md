# Portal do profissional de saúde

**Problema:** saudação quebrada ("Olá, Dra.!"), agenda sem resumo nem navegação por dia, status em código.

| Melhoria | Efeito |
|---|---|
| Saudação com título e nome ("Olá, Dra. Ana!") | Correção de defeito P1 |
| Resumo do dia ("n atendimentos marcados · confirmados · a confirmar · cancelados") e destaque do **próximo atendimento** quando o dia é hoje | Organização da rotina |
| Navegação **‹ Anterior · Hoje · Amanhã · Próximo ›** e seletor de data | Menos digitação |
| Situação em palavras; atendimentos encerrados esmaecidos | Leitura |
| Assistente com sugestões de agenda de amanhã e documentos | Dúvidas |

**Fora do escopo desta fase (registrado):** registrar comparecimento/falta pelo profissional. A API reserva a escrita de presença à recepção e ao gerente (`403` verificado no navegador); mudar isso é decisão de produto e de permissões (Fase 08/10). A tela informa que o comparecimento é registrado pela recepção. O portal permanece administrativo, sem prontuário.
