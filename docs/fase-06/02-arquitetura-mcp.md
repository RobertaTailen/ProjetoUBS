# Arquitetura MCP e decisões

Incremento opcional do monólito modular. O SDK existe somente na borda de protocolo e no cliente de demonstração. Os três agentes e o orquestrador continuam chamando diretamente o Tool Executor; não transitam pelo subprocesso MCP.

## C4 nível 1 — contexto

```mermaid
flowchart LR
  P[Paciente e equipe] --> E[EloSaúde]
  I[Integrador] -- FHIR somente leitura --> E
  C[Cliente MCP local autorizado, dados sintéticos] -- stdio --> E
```

## C4 nível 2 — contêineres

```mermaid
flowchart LR
  B[Navegador] -- REST e Bearer --> A[FastAPI]
  A --> D[(SQLite da demonstração)]
  A --> G[Agentes internos e executor]
  C[Cliente SDK Python] -- pipes stdio, sem porta --> M[Subprocesso MCP opcional]
  M --> T[(SQLite temporário sintético isolado)]
  A -. relatório sintético separado, sem estado ao vivo .-> R[Resumo de avaliação MCP]
```

## C4 nível 3 — componentes

```mermaid
flowchart TD
  C[Cliente MCP independente] --> S[SDK: negociação e stdio]
  S --> L[Entrada limitada e handlers]
  L --> X[Adaptador: sessão, prazo, repetição e limites]
  X --> R[Tool Registry e Executor existentes]
  R --> B[LeiturasControladas]
  B --> V[Serviços existentes, vínculo e query_only]
  X --> AU[Serviço: sessão validada e auditoria obrigatória]
  AU --> D[(Banco sintético explícito)]
  V --> D
  O[Orquestrador e agentes internos] --> R
```

Pacote `app/mcp_local/` separado de `app/integracoes/`, cuja regra anterior continua reservada ao FHIR somente leitura. Nenhuma dependência nova do domínio em SDK, rotas, servidor ou cliente. `app/isolamento.py` fornece proteção opt-in de caminhos na base da arquitetura, sem importar camadas superiores.

| ADR | Decisão | Consequência |
|---|---|---|
| 49 | MCP é adaptador opcional do registro/executor | sem segunda implementação de SQL, negócio ou autorização |
| 50 | somente stdio, subprocesso do cliente | nenhuma porta, HTTP remoto ou descoberta em rede |
| 51 | descoberta derivada do registro e filtrada por perfil | hints não autorizam; execução repete política |
| 52 | token backend e conferência do perfil atual no banco | stdio não autentica; perfil/IDs não vêm dos argumentos |
| 53 | base temporária explicitamente identificada, fail-closed | sem fallback para SQLite convencional; não é isolamento contra administrador do SO |
| 54 | SDK e transitivas em requisitos opcionais | backend/portais/agentes continuam sem SDK ou MCP |
| 55 | auditoria antes do sucesso e resumo separado | falha fecha resposta; memória do subprocesso não se mistura ao painel |
| 56 | sessão limitada, ferramentas de leitura, sem geração | sem recursos, sampling, terminal, escrita ou aprovação do modelo por interoperabilidade |

REST atende os portais e integrações HTTP; FHIR traduz recursos de saúde; Function Calling representa uma sugestão de chamada do modelo; MCP padroniza descoberta e invocação entre processos. Nenhum substitui automaticamente os outros. Nesta fase MCP não depende de modelo.

