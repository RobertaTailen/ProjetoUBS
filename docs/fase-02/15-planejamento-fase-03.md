# Plano da Fase 03 — integração de LLM e AI Core inicial (não executado)

## Objetivo

Melhorar a compreensão das mensagens e as respostas administrativas com um modelo local, **sem** dar a ele poder de alterar dados.

## Pré-condições

1. Esquemas de resposta na API (AU-18), base para ferramentas.
2. Conjunto de avaliação escrito por **outra pessoa**, incluindo emergências.
3. Decisão sobre os riscos R1 e R2.

## Arquitetura proposta

```
mensagem → emergência (determinística) → provedor LLM → saída estruturada validada
        → guarda determinística → serviço autorizado → auditoria
                      └─ falha ou dúvida → classificador atual ou tarefa humana
```

- **Provedor:** uma interface pequena em `ia/provedor.py` com implementação para o servidor local do LM Studio (API compatível com OpenAI, `127.0.0.1:1234`). Segunda implementação só quando houver necessidade.
- **Saída estruturada:** esquema Pydantic com `intencao`, `confianca`, `trecho_justificativa`; o que não validar é descartado.
- **Prompts:** arquivos versionados; o texto do paciente entra como dado delimitado, nunca como instrução.
- **Indisponibilidade:** tempo limite curto, sem repetição na requisição, volta ao classificador atual.
- **Segurança:** só local; sem identificação do paciente no prompt; sem ferramentas de escrita; emergência e guarda continuam antes e depois do modelo; interruptor para desligar.

## Entregas incrementais

1. Interface do provedor e simulador para testes.
2. Medição em modo sombra: o LLM sugere e nada muda; comparar com o classificador.
3. Uso na interpretação, ainda atrás da guarda, se superar o atual.
4. Reescrita do assistente com revisão das saídas.

## Testes

Contrato do provedor, respostas inválidas, tempo esgotado, serviço fora, injeção de instruções, `ml.avaliar_acoes` e `ml.avaliar_seguranca` com o LLM ligado.

## Critérios de aceite

- Zero confirmações indevidas e zero alterações nos cenários adversariais.
- Detecção de emergência não pior que a atual.
- Precisão das ações ≥ 95% em conjunto independente e cobertura maior que a atual (42,9% em confirmar).
- Com o modelo desligado, comportamento idêntico ao de hoje.
- Latência definida e medida na máquina alvo.

## Dependências e impactos

LM Studio e um modelo instalados pelo responsável (download e hardware não avaliados). Nenhuma biblioteca nova é necessária para o primeiro incremento. Impactos: latência maior, resultados menos determinísticos, auditoria precisa registrar modelo e versão do prompt.

## Fora da Fase 03 inicial

Agentes, orquestrador, MCP, RAG vetorial, ontologia, memória, ML preditivo, multimodal.
