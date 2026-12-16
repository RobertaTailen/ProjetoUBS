# Demonstração acadêmica — até três minutos

Preparar ambiente opcional antes da apresentação: instalar requisitos, executar demonstração uma vez, ter painel aberto em base sintética separada e verificar recursos. Não usar iniciar_windows.bat nos ensaios, nem apontar para originais. A duração de preparação/importação/seed varia com hardware e fica fora do roteiro ao vivo.

| Tempo | Ação e evidência |
|---|---|
| 0:00–0:25 | mostrar portal/assistente convencionais, sem subprocesso MCP |
| 0:25–1:20 | executar python scripts/mcp_demo_client.py; explicar negociação, catálogo filtrado e consulta de vagas/FAQ sobre base sintética |
| 1:20–1:55 | mostrar relatório: sete equivalências, tentativa gerencial pelo paciente e escrita recusadas, sem mudar consulta |
| 1:55–2:25 | mostrar encerramentos e painel: avaliação separada, nenhuma métrica presumida de processo ativo |
| 2:25–3:00 | consultar novamente o portal/assistente e explicar que agentes usam executor diretamente |

Se hardware atrasar a preparação, usar o bruto previamente obtido e identificar que é reprodução da avaliação, sem simular nova comunicação. Não afirmar que foi executado ao vivo quando apenas abriu um relatório.

| Pergunta | Resposta |
|---|---|
| Por que MCP com REST? | clientes MCP descobrem schemas e invocam uma interface padrão; portais continuam em REST |
| Substitui Function Calling? | não; um modelo pode sugerir chamada, mas protocolo e backend controlam transporte e execução |
| Substitui FHIR? | não; FHIR representa interoperabilidade de dados de saúde, MCP expõe capacidades administrativas limitadas |
| Agentes internos dependem dele? | não; continuam chamando diretamente o executor |
| Qual problema resolve? | adapta o catálogo e as leituras já protegidas para um cliente compatível em outro processo |
| Como protege pacientes? | sessão backend, perfil/vínculo revalidados, schemas sem IDs arbitrários, base sintética, leitura e auditoria |
| Funciona sem Llama? | sim; a avaliação inteira de MCP não utiliza inferência |

Demonstração experimental não é homologação SUS, liberação de produção, aprovação do modelo ou avaliação independente.

