# Design System EloSaúde

Arquivos: [`app/static/elosaude.css`](../../app/static/elosaude.css) (tokens e componentes) e [`app/static/elosaude.js`](../../app/static/elosaude.js) (utilitários `ES`). Compartilhados por `index.html` (recepção, gestor, agente comunitário) e `portal.html` (paciente, profissional). HTML/CSS/JS puros; identidade, nome e logotipo preservados; CSP inalterada (`'self'`).

## Princípios

1. **Uma ação principal por bloco**, com o resto em peso menor.
2. **Linguagem de pessoa, não de sistema:** nenhum código (`AGENDADA`), nenhuma sigla de arquitetura nas telas de uso diário.
3. **Toque primeiro:** alvos ≥ 44 px no celular (≥ 40 px no desktop), texto base 16 px, nenhum texto abaixo de 12 px.
4. **Confirmar com contexto:** quem, quando, com quem, e o que acontece depois.
5. **Segurança preservada:** emergência (192/188) sempre visível, aviso de que não há triagem, dados mascarados, nada de escrita pela IA.

## Tokens

| Token | Valor | Uso |
|---|---|---|
| `--verde` / `--verde-escuro` / `--verde-claro` | #0b6e4f / #084b39 / #e8f4ef | Marca, ação primária, seleção |
| `--texto` / `--cinza` | #1d2b25 / #5b6962 | Texto e texto secundário (contraste ≥ 5:1 sobre branco) |
| `--alerta` + fundo/borda | #8a4b05 / #fff8e6 / #ecd9a4 | Atenção (pendências, fora da meta) |
| `--erro` + fundo/borda | #b42318 / #fff4f2 / #efc4bf | Erro, urgência, ação destrutiva |
| `--toque` | 44 px | Altura mínima de controles |
| `--raio`, `--sombra` | 14 px, sombra suave | Cartões |

Tipografia: Inter/system-ui, 16 px base, títulos 18–32 px, entrelinha 1,5.

## Componentes

| Componente | Classe | Observações |
|---|---|---|
| Cabeçalho | `.topo`, `.marca`, `.quem` | Fixo; no celular o nome do usuário desce para a segunda linha |
| Faixa de emergência | `.emergencia` | Uma linha; números sempre visíveis; texto longo só no desktop e repetido no rodapé do celular |
| Abas | `nav.abas` | Quebram em linhas no celular (sem rolagem lateral escondida); ocultas quando o perfil tem uma só tela |
| Cartão | `.card`, `.card.destaque` | Destaque = informação principal da tela |
| Botões | `.btn`, `.sec`, `.perigo`, `.grande`, `.pequeno` | `pequeno` = 40 px no desktop e 44 px no celular |
| Campos | `input`, `select`, `label` | Rótulo sempre visível; foco com anel verde; `--toque` de altura |
| Opções grandes | `.opcoes` (rádio estilizado) | Escolha de atendimento no portal do paciente |
| Selos de situação | `ES.badge()`, `.st-*` | Texto humano; cor + texto (nunca só cor) |
| Indicadores | `.kpis`, `.kpi`, `.atencao`, `.bom` | Amarelo só quando fora da meta ou exige ação |
| Alertas | `.alerta`, `.atencao`, `.erro` | `role` correto por tipo |
| Tabelas | `table` | Viram blocos rotulados (`data-rotulo`) em ≤ 640 px |
| Recolhíveis | `details.recolhe` | Conteúdo secundário (histórico, técnico, listas longas) |
| Estado vazio | `ES.vazio()` | Ícone + frase útil |
| Carregando | `ES.carregando()`, `#carregando` | Texto + indicador |
| Aviso temporário | `ES.toast()` | Some sozinho (5,5 s; erros 9 s); `role=status`/`alert` |
| Confirmação | `ES.confirmar()` | `<dialog>` modal; ação destrutiva abre com foco em "Voltar/Não, manter" |

## Mensagens

Erros vêm de `ES.mensagemErro()`: usa o `detail` humano da API; 403/429/5xx têm texto próprio; "Nada foi alterado" quando a falha é de conexão ou servidor.
