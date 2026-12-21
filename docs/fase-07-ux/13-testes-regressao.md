# Testes de regressão

## Suíte automatizada (pytest)

| Execução | Resultado | Duração | Cobertura de `app/` |
|---|---|---|---|
| Referência histórica da Fase 06 | 973 aprovados | 1083 s | 97,531192% |
| Baseline em `76750ca` (navegador rodando em paralelo) | 971 aprovados, **2 falhas de timeout** do `initialize` do MCP; as duas **passam isoladas** (43 s) | 1706 s | 97,5577% (3675/3767) |
| **Final, `feature/ux-product-experience`** (sem carga paralela) | **973 aprovados, 0 falhas**, 11 avisos (os mesmos de sempre: deprecação do scikit-learn) | **915 s** | **97,5312% (3674/3767)** |

Os 973 testes históricos foram preservados e passam; nenhum teste foi removido, alterado ou relaxado. Evidências: `evidencias/testes/suite-baseline.txt`, `suite-final.txt`, `cobertura-baseline.json`, `cobertura-final.json`.

A duração menor (1083 s histórico → 915 s) e a eliminação da falha do `initialize` sob carga são coerentes com a importação tardia do scikit-learn (`b6ca761`), mas o ganho não foi medido isoladamente e depende da carga da máquina; não deve ser tratado como melhoria comprovada de desempenho.

## Contratos e segurança

- 54 operações REST antes e depois (contadas no OpenAPI); nenhuma rota, esquema ou permissão do backend foi alterado nesta fase. As mudanças de `app/` são: importação tardia do scikit-learn (3 arquivos de `app/ia`, 6 linhas), os arquivos estáticos de interface e `knowledge/faq.json`.
- CSP e cabeçalhos de proteção inalterados (`default-src 'self'`; os novos `elosaude.css/js` são do mesmo domínio).
- Permissões verificadas no navegador com chamadas reais: ACS recebe `403` em tarefas, indicadores, pacientes e fila; profissional recebe `403` ao registrar presença; paciente não vê telas administrativas; recepção não vê Indicadores, Cadastros nem IA.
- Dados pessoais: telefone do ACS continua mascarado; CNS/CPF continuam mascarados na busca de pacientes.
- Sem escrita autônoma pela IA, sem novos agentes, sem alteração do MCP, sem geração real, sem rede externa, sem download de modelos.

## Navegador

176/176 verificações (ver [12](12-testes-usabilidade.md)). Os roteiros antigos de navegador (90/90 e 112/112) não foram reexecutados porque dependem do HTML substituído; as funções que cobriam (login, portais, agentes, painel MCP) foram recobertas pelo novo roteiro, exceto a **verificação específica dos painéis técnicos de agentes/MCP/ferramentas**, que foi preservada no código (bloco de IA mantido literalmente) e coberta apenas por testes de API e por inspeção visual da aba "IA (técnico)", não por asserções de navegador. Essa é uma lacuna declarada.
