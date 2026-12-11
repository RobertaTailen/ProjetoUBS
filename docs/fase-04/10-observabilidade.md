# Observabilidade de ferramentas

`AI_FERRAMENTA` na auditoria somente de inclusão registra etapa, nome controlado, resultado, duração medida, provedor, modelo, modo, versão do prompt, mecanismo simulado e tokens informados. Não registra mensagem completa, parâmetros, trechos de resultados pessoais, CPF/CNS, telefone, token de login/link ou exceção livre. Nomes desconhecidos são agregados como `nao-registrada` para limitar cardinalidade.

Eventos de execução e de interação são distintos. Chamadas aprovadas significam entrada/autorização/resultado verificados com sucesso. Falhas incluem execuções recusadas; bloqueios de segurança e erros de parâmetros também têm contadores próprios e não devem ser somados como categorias exclusivas. Fallback é contado por interação. As tentativas sem vaga no semáforo são medidas e registradas, sem entrar numa fila.

Os agregados têm trava, pertencem ao processo atual e reiniciam com ele. Contagens e média abrangem a execução do processo; P95 usa até 2048 durações recentes de chamadas e informa o tamanho da amostra. Sem observações, latência é desconhecida (`null`/“—”), não zero. Em simulação, o modelo é `roteiro-ferramentas-v1`; o mecanismo efetivo é `roteiro-simulado`, mesmo quando o contrato de transporte configurado é nativo. As medições reais de Llama pertencem aos relatórios do harness, sem serem somadas artificialmente aos contadores da aplicação.

Resultados de ferramentas são transitórios. Metadados são acumulados durante as leituras e persistidos pelo serviço ao final, antes da resposta e sem manter escrita aberta durante inferência. Se a auditoria falhar, a API não entrega o resultado como sucesso. Agregados de processo podem registrar uma tentativa cuja transação de auditoria depois falhou; não representam confirmação de persistência.

## Painel gerencial

`GET /api/v1/ia/ferramentas` exige gerente e tem contrato de resposta. A aba **Inteligência Artificial** existente mostra registro/perfis/versões, gates, modo/modelo, chamadas, execuções aprovadas, bloqueadas, erros, acessos negados, fallback, origens real/simulada, média/P95, ferramentas mais usadas e relatório de avaliação disponível. Não existe botão ou endpoint para liberar os gates, mudar modelos ou habilitar escrita.

O campo de consulta administrativa do gerente usa o mesmo serviço do assistente e somente indicadores agregados/conhecimento/vagas autorizados. Não permite impersonar um paciente ou profissional. Detalhes técnicos não aparecem nos cartões do paciente. Escala entre processos, retenção e monitoramento de produção continuam pendentes.
