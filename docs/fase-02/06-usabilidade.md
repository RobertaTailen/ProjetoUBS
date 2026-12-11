# 02.4 — Telas, usabilidade e acessibilidade

A identidade visual foi preservada.

## Alterações

- Recepção: aba **Pacientes** com busca por nome, CPF ou CNS (documentos mascarados), cadastro, mensagem de duplicidade e estado vazio.
- Gerente: vagas oferecidas, aceitas e efetivamente reaproveitadas separadas.
- Todos: indicação de carregamento, botão desabilitado durante o envio, aviso quando não há conexão ("nada foi confirmado"), sucesso somente após resposta da API.
- Acessibilidade: `th scope="col"`, cabeçalhos nas tabelas de faltas, `aria-current` nas abas, contraste do selo de cancelada.
- Celular (375 px): linhas de tabela empilhadas com rótulo; aviso do portal fixo no rodapé.

## Verificação no navegador

Edge sem interface, controlado pelo protocolo DevTools, cliques pelo DOM: **58 de 58** verificações, repetidas depois da modularização ([saída](evidencias/ui-depois.txt), [roteiro](evidencias/scripts/ui.py)). Na Fase 01 foram 44 de 45; o roteiro foi ampliado.

Erros HTTP observados são os provocados de propósito: 401 (senha errada), 409 (paciente repetido) e 404 (link inexistente). Nenhuma exceção de JavaScript.

Telas: [pacientes](evidencias/telas/13-pacientes.png) · [assistente](evidencias/telas/11-assistente.png) · [tarefas no celular](evidencias/telas/m-gerente-tarefas.png).

## Não verificado

Leitor de tela, navegação completa só por teclado, medição de contraste em todas as combinações, outros navegadores, aparelhos reais e **teste com usuários**, incluindo idosos. Não se declara conformidade com a WCAG.
