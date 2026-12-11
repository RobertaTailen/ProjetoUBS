# Segurança residual e decisões funcionais

## Emergência

Preservados o detector determinístico, as expressões contextuais e a similaridade de caracteres contra frases de risco e administrativas. Ampliadas as famílias de desesperança, desejo de não acordar, autoagressão e alteração conjunta de rosto/fala. O código não classifica gravidade, não diagnostica e não substitui triagem.

As três falhas conhecidas da Fase 02 agora têm regressões explícitas. Na primeira avaliação interna nova, duas outras mensagens (“nunca mais acordar” e “me ferindo”) escaparam. A falha foi reproduzida antes da correção ([vermelho](evidencias/revisao-emergencia-red.txt)) e essas famílias foram incluídas. O [primeiro relatório](evidencias/avaliacao-ai-core-primeira.json) foi preservado. A avaliação posterior é **regressão sobre conjunto conhecido**, não avaliação independente.

Possível risco é tratado antes do classificador e do LLM, com texto fixo, consulta preservada e tarefa urgente quando o banco permite. No assistente, falha no registro não impede a orientação e a resposta informa que não foi possível avisar a recepção. A fila não é monitorada continuamente e o sistema não aciona uma equipe ou serviço de emergência.

Os portais e a tela de entrada mostram acesso direto a 192 e 188; tarefas urgentes aparecem primeiro, com destaque e aviso de atendimento humano. Fontes oficiais consultadas em 11/12/2026: [SAMU](https://www.gov.br/saude/pt-br/composicao/saes/samu-192) e [prevenção do suicídio](https://www.gov.br/saude/pt-br/assuntos/saude-de-a-a-z/s/suicidio-prevencao). Os critérios do software ainda precisam de revisão clínica e avaliação independente.

## Lista de espera: antecipação

Agendar diretamente mantém o interesse na fila. Uma oferta não é feita para horário igual ou posterior a uma consulta equivalente já ativa e futura. O aceite revalida tipo de profissional, estado da oferta, disponibilidade, data e duplicidade. Quando há uma consulta equivalente posterior, a original é cancelada e substituída dentro da transação; lembretes, tarefas, fila, oferta e auditoria acompanham a operação. Falha desfaz tudo, inclusive quando o chamador do serviço captura a exceção, por meio de savepoint.

Equivalência significa **mesmo tipo de profissional**, único atributo de modalidade existente no MVP; não implica equivalência clínica. Mais de uma consulta futura do mesmo tipo exige decisão da recepção (409), sem escolher uma arbitrariamente. Solicitações de outros tipos permanecem na lista. A interface pede confirmação explícita e explica a substituição.

## Confirmações

O texto informa como corrigir engano, remarcar ou cancelar pelo portal ou com a recepção. Abrir orientação ou link de consulta é leitura. Cancelar exige ação explícita e confirmação. A asserção de texto exato de `test_ct102` foi atualizada por esta decisão autorizada; sua verificação de persistência permanece.

## Privacidade

`app/privacidade.py` oferece proposta opcional de retenção e controle de novos textos de entrada. Não há exclusão automática e nenhum prazo ou base legal de produção foi aprovado. Com `AGENDAUBS_ARMAZENAR_TEXTO=0`, novos textos de entrada e seus trechos nas tarefas são substituídos por marcador; os dados anteriores permanecem. Metadados necessários ao contato e textos institucionais de saída seguem o funcionamento anterior.

Somente dados sintéticos. O AI Core bloqueia geração fora do modo de demonstração, recusa identificadores reconhecíveis e não recebe resultados do histórico pessoal. Nome em linguagem livre pode escapar da detecção: isso reforça a proibição de dados reais e não permite alegar anonimização garantida.
