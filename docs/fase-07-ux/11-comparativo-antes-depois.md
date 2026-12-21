# Comparativo antes e depois

Capturas na mesma resolução e com a mesma semente sintética: `evidencias/antes/` e `evidencias/depois/` (nomes idênticos: `<perfil>-<tela>-<celular|desktop>.png`). Medições automáticas: `evidencias/testes/achados-antes.json` e `achados-depois.json`.

## Medições (21 telas × 2 tamanhos)

| Medida | Antes | Depois |
|---|---|---|
| Alvos de toque < 44 px, **celular** (soma das 21 telas) | 245 (todas as 21 telas) | **0** |
| Textos < 12 px, celular / desktop | 135 / 101 | **0 / 0** |
| Rolagem horizontal | 0 | 0 |
| Campos sem rótulo / botões sem nome | 0 / 0 | 0 / 0 |
| Erros de console ou HTTP inesperados | 0 | 0 |
| Contraste de 18 pares de cores dos tokens (AA ≥ 4,5:1) | não medido | **18/18** (mín. 5,35) — `testes/contraste.json` |
| Painel do gestor, altura (desktop / celular) | 5.952 / 6.000+ px | **1.520 / 2.569 px** |
| Aba de IA do gestor, altura (desktop / celular) | 1.467 / 6.000+ px | **1.041 / 1.669 px** |
| Busca ativa do ACS, altura no celular | 3.740 px | **2.216 px** |

Nota sobre alvos no desktop: botões `pequeno` medem 40 px no desktop (44 px no celular); links dentro de texto corrido são isentos pelas WCAG 2.2 (2.5.8). A medição bruta "< 44 px" no desktop segue acima de zero por esse motivo (249 → 104), e a verificação de aceite usa ≥ 40 px para botões (aprovada nos 5 perfis).

Honestidade sobre custo: a agenda da recepção no celular ficou **mais longa** (1.531 → 2.145 px) porque ganhou o resumo do dia e botões de 44 px; é a troca pretendida (toque seguro e informação de decisão no topo).

## Pares para comparar

| Tela | Antes | Depois |
|---|---|---|
| Login (celular) | ![](evidencias/antes/login-entrada-celular.png) | ![](evidencias/depois/login-entrada-celular.png) |
| Paciente — início (celular) | ![](evidencias/antes/paciente-inicio-celular.png) | ![](evidencias/depois/paciente-inicio-celular.png) |
| Paciente — horários (celular) | ![](evidencias/antes/paciente-buscar-horarios-celular.png) | ![](evidencias/depois/paciente-buscar-horarios-celular.png) |
| Paciente — assistente (celular) | ![](evidencias/antes/paciente-assistente-pergunta-livre-celular.png) | ![](evidencias/depois/paciente-assistente-pergunta-livre-celular.png) |
| Link do lembrete (celular) | ![](evidencias/antes/paciente-link-lembrete-celular.png) | ![](evidencias/depois/paciente-link-lembrete-celular.png) |
| Recepção — agenda do dia (desktop) | ![](evidencias/antes/recepcao-recepcao-desktop.png) | ![](evidencias/depois/recepcao-recepcao-desktop.png) |
| Recepção — tarefas (celular) | ![](evidencias/antes/recepcao-tarefas-celular.png) | ![](evidencias/depois/recepcao-tarefas-celular.png) |
| Profissional (celular) | ![](evidencias/antes/profissional-inicio-celular.png) | ![](evidencias/depois/profissional-inicio-celular.png) |
| ACS — busca ativa (celular) | ![](evidencias/antes/acs-busca-celular.png) | ![](evidencias/depois/acs-busca-celular.png) |
| Gestor — indicadores (desktop) | ![](evidencias/antes/gerente-painel-desktop.png) | ![](evidencias/depois/gerente-painel-desktop.png) |
| Gestor — IA (desktop) | ![](evidencias/antes/gerente-inteligencia-desktop.png) | ![](evidencias/depois/gerente-inteligencia-desktop.png) |

Nas capturas de página inteira o cabeçalho fixo aparece no meio da imagem: é efeito da captura, não da tela. Capturas de interação (diálogos, remarcação, tarefas) estão em `evidencias/depois/jornadas-*.png`.
