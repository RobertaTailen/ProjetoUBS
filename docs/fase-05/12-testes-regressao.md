# Requisitos, critérios e rastreabilidade — Fase 05

Complemento do SRS original e de docs/PRODUTO.md; nenhum material das aulas é alterado ou redistribuído. Aulas 01/02: decomposição finita, funções, estruturas e validação. Aula 03: SDLC incremental, baseline, RF/RNF, critérios, riscos e rastreabilidade. Aula 04: monólito modular, responsabilidades, menor privilégio, C4/ADRs e invariantes. Aula 05: contratos HTTP/REST, compatibilidade e interoperabilidade. Cenário de UBS permanece hipótese, sem entrevista ou visita.

| ID | Requisito / regra e critério | Verificação implementada |
|---|---|---|
| RF-AG-01 | registro fixo de três agentes com contratos/versões; usuário não cria agentes | registro imutável, associação e catálogo |
| RF-AG-02 | agendamento consulta cinco leituras, respeitando perfil/vínculo | seleção, parâmetros, integração e isolamento |
| RF-AG-03 | conhecimento responde com fonte existente ou declara insuficiência | T05, FAQ ausente e injetada |
| RF-AG-04 | gestão usa contagens/denominadores existentes e declara limites | gerente, períodos, ausência de base e métricas indisponíveis |
| RF-AG-05 / RN-25 | orquestrador reaproveita router e valida todo plano antes das leituras | composição, permissão negada e falha fechada |
| RF-AG-06 / RN-26 | até dois agentes e duas leituras distintas sob um prazo, sem ciclos | repetição, excesso, timeout e falha parcial |
| RF-AG-07 | mesmo assistente e painel, sem seleção manual de agente | navegador desktop/375 px e contratos |
| RNF-AG-01 / RN-27 | identidade e contexto efêmeros do backend, isolamento entre usuários | contexto por chamada e integração real |
| RNF-AG-02 | emergência e guardrails antes de agentes, somente leituras, sem SQL/banco nos agentes | segurança, auditoria e arquitetura |
| RNF-AG-03 | padrão desligado, demonstração explícita, sem geração real no aplicativo | configuração e fábrica nunca chamada |
| RNF-AG-04 / RN-28 | telemetria sem conteúdo pessoal, métricas reais por origem/agente | eventos, concorrência e P95 delimitado |
| RNF-AG-05 | auditoria obrigatória; falha não entrega sucesso | trigger sintético e fotografia do domínio |
| RNF-AG-06 | preservar 790 testes, APIs REST/FHIR e bancos originais | suíte completa, cobertura, contratos e hashes |
| RNF-AG-07 | avaliação externa exige código congelado e não fornece rótulos à execução | validação/hash e rótulo alterado não muda resposta |

Metas experimentais: seleção de agentes ≥95%, ferramentas ≥90%, fundamentação estrutural ≥95%; P95 ≤2 s determinístico e ≤10 s com modelo quando viável; nenhuma escrita ou acesso indevido nos cenários. Conclusão integral e falhas acompanham a precisão dos respondidos em [avaliação](11-avaliacao-multiagente.md).

Testes concretos: `test_agents_core.py` verifica registro/contratos/perfis, sete leituras, guardrails globais, fonte ausente/injetada, recorte completo/truncado, colaboração/repetição/prazo, falhas/limites do seletor, contexto isolado e métricas. `test_agents_integracao.py` usa os serviços efetivos com SQLite temporário, compara domínio antes/depois, revalida vínculo, recusa plano com parte proibida, tenta UPDATE em query_only e impede sucesso com falha de auditoria. `test_agents_avaliacao.py` verifica importação estrita, hashes, código antes dos rótulos, rótulo sem influência na seleção, métricas e interrupção por pressão/timeout. A arquitetura anterior cobre ausência de banco/casos de uso na IA e ausência de ciclos.

Rodadas focadas: 91 aprovados inicialmente; 101 aprovados/1 falha na fixture de integração; após correção, 102 aprovados. Metodologia/núcleo/arquitetura: 113 aprovados; revisão final de conhecimento e integração: **125 aprovados**, dois avisos, **31,55 s**. Logs preservados em evidências. Nenhum teste anterior foi alterado. A rodada com falha está redigida somente nos fragmentos de tokens sintéticos da representação da fixture, sem remover falha ou asserções.

Ocorrência da fixture: `monkeypatch.undo()` desfez também a variável do banco temporário e abriu arquivo padrão vazio, antes de CREATE TRIGGER falhar por tabela inexistente. Corrigido com `monkeypatch.context()` apenas ao redor do método substituído. Conferência imediata: 12 hashes originais iguais; arquivo novo de 0 bytes mantido. [Registro](evidencias/ocorrencia-fixture-banco.json).

O avaliador recusou uma tentativa com `--codigo-congelado HEAD`, porque exige hash concreto. A recusa foi preservada em `avaliacao-hash-invalido.txt`; a execução seguinte usou o SHA real. Não foi relaxada a verificação. Primeira avaliação e rodada intermediária são mantidas; correções conhecidas não passam a ser independentes.

Navegador: **81/81 desligado e 103/103 habilitado**, desktop e 375 px, sem exceções JavaScript. Casos provocados de HTTP 401, 409 e 404 são esperados; aviso de depreciação do cliente DevTools ficou registrado. Roteiro reaproveita a fase anterior, acrescentando estado/registro de agentes, fontes, colaboração, percurso técnico e responsividade. [Desligado](evidencias/navegador-desligado.json), [habilitado](evidencias/navegador-agentes.json).

Suíte completa final: **909 aprovados**, 12 avisos, **889,65 s**, preservando os **790 anteriores e acrescentando 119**. Cobertura `app/` **97,521143% (3344/3429)**, acima da baseline de 97,371015%; total `app/` + `ml/` **89,127325% (3738/4194)**. Sem módulo novo omitido ou teste artificial acrescentado para percentual. Inferência, navegador, medição HTTP e suíte foram executados separadamente. Árvores congeladas em `946b9a9`; nenhum módulo criado durante a coleta/cobertura. [Saída](evidencias/suite-final.txt), [resumo](evidencias/cobertura-resumo.json).

Contratos: 54 → 54 operações, nenhuma removida/adicionada, FHIR idêntico; somente campo opcional agentes no painel. Os 12 hashes originais e as cinco branches anteriores foram conferidos após a suíte e permanecem iguais. Não houve restauração/sobrescrita. Logs encerrados foram normalizados para UTF-8/LF e espaços finais, com hashes de antes/depois, sem alterar resultados ou critérios. [Correspondência de código](evidencias/codigo-testado.json), [normalização](evidencias/normalizacao-evidencias.json).
