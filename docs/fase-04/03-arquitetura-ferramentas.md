# Arquitetura das ferramentas

Incremento do monólito modular; Python 3.13, FastAPI, SQLite, REST, OpenAPI, FHIR e a guarda tradicional permanecem. Não há agentes, MCP, terminal ou acesso de banco no pacote `ia`.

## C4 — contexto e contêineres

Paciente, profissional e gerente usam os portais existentes. O navegador chama um processo FastAPI e ele usa SQLite. LM Studio é outro processo na mesma máquina, opcional, com transporte exclusivamente em loopback. Não existem integrações novas externas.

## C4 — componentes

```mermaid
flowchart LR
  U[Portais existentes] --> R[Rotas: autenticação e contratos HTTP]
  R --> C[Serviço de comunicação]
  C --> G[Emergência e guardrails]
  C --> O[Fluxo limitado de ferramentas]
  O --> P[Contrato do provedor e prompts]
  P -. desabilitado, validação real pendente .-> L[LM Studio]
  P --> S[Simulador explícito]
  O --> E[Registro e executor puro]
  E -- capacidade de leitura injetada --> A[Adaptador de serviços autorizado]
  A --> D[Serviços de domínio existentes]
  D --> B[(SQLite: conexão query_only)]
  C --> T[Auditoria de metadados e métricas]
```

O executor não importa serviços nem banco; recebe uma capacidade limitada. O adaptador na camada de serviços revalida perfil/vínculo e usa conexão exclusiva com `query_only`, limite de espera e interrupção de consultas pelo prazo. Não passa conexão, SQL, identidade ou funções arbitrárias ao modelo. A consulta de vagas reutiliza a mesma lógica de disponibilidade, sem executar a expiração que pertence ao fluxo convencional.

## ADRs 27–33

| ADR | Decisão | Motivo e consequência |
|---|---|---|
| 27 registro centralizado | conjunto fixo e imutável, com schemas e metadados | modelo não cria funções; catálogo filtrado por perfil |
| 28 executor controlado | valida entrada, autorização, prazo e saída a cada chamada | falha fechada; adaptador é capacidade restrita e testável |
| 29 separação leitura/escrita | sete leituras; sete escritas apenas documentadas e bloqueadas | leitura não altera agenda ou fila; auditoria técnica é persistida separadamente |
| 30 autorização fora do LLM | login validado pela API, vínculo resolvido pelo serviço | parâmetros de paciente/profissional/perfil são recusados; verificação repetida no adaptador |
| 31 confirmação explícita | futuras escritas exigem proposta imutável e confirmação específica | nenhum texto do modelo ou clique informativo confirma uma operação |
| 32 limites de execução | no máximo duas ferramentas e duas gerações, prazo total e sem repetição | sem loop autônomo; SQLite interrompe consultas; callback Python não é sandbox de CPU |
| 33 reutilização futura | registro e executor independem do transporte HTTP/MCP | agente ou MCP futuros precisarão autenticar e construir contexto próprio; nenhum é implementado agora |

Gate B bloqueado e Gate C pendente significam que a implementação fica restrita à avaliação simulada, desligada por padrão. A política de ativação pertence ao backend e não é alterável por texto, pedido HTTP ou saída de modelo.
