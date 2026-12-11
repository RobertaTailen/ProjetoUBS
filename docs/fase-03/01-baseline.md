# Baseline da Fase 03

Data: 11/12/2026. Branch de origem: `fix/critical-stabilization`. Hash completo: `0bd8e3e7b92a8aa4fb2ee754f05d11f0035b4d37`.

Na primeira inspeção, não havia alterações em arquivos rastreados. O único item não rastreado era `projeto-original/`; seu conteúdo pertence ao usuário e será preservado e ignorado. A documentação desta fase foi criada pelo executor durante a medição. `main` e a branch da Fase 02 serão preservadas.

## Medição nova

Suíte iniciada antes das alterações no código:

```powershell
.venv\Scripts\python.exe -m pytest -q --cov=app --cov=ml --cov-report=term-missing --cov-report=json:docs/fase-03/evidencias/cobertura-baseline.json
```

Resultado: **324 aprovados**, 12 avisos, 943,57 s. Cobertura de `app/`: **95,413%**, 1477 de 1548 instruções. Cobertura combinada `app/` e `ml/`: 87,624%. [Saída](evidencias/baseline.txt), [JSON de cobertura](evidencias/cobertura-baseline.json). A tentativa inicial no sandbox não iniciou o launcher do Python; a execução foi repetida com a permissão apropriada, sem recriar ou alterar o ambiente.

Avaliação sintética das ações: 120 mensagens, 15 confirmações executadas, zero confirmações indevidas; 20 links de cancelamento, zero indevidos; 70,8% encaminhadas a pessoa. O caso “vou nesse horário mesmo” segue como tarefa de remarcação. Conferir [ações](evidencias/acoes-baseline.txt) e [segurança](evidencias/seguranca-baseline.txt). Não são avaliação independente.

## Preservação

| Arquivo | SHA-256 inicial |
|---|---|
| `agendaubs_v2.db` | `922C250F83DB8D5DE4A5F40EF539358C0435E28541608B8C0D077F19599741D4` |
| `agendaubs_v2.db.backup-20261210-192005` | `707BEE67AC77FF1F646306BD9A4E02AFECACDA2DAA3A6B37414F290836CD68F1` |

Os testes usam bancos temporários sintéticos. Estado e hashes de documentos originais em [estado-inicial.json](evidencias/estado-inicial.json).

## Fontes locais lidas

Relatórios Markdown das fases 01 e 02; `docs/PRODUTO.md` (caminho real do produto); manual, código, testes, SRS original de 29 páginas, protótipo PDF de 5 páginas, protótipos HTML e materiais do Módulo 2 em `formacao/`. Os slides tratam decomposição, Python, SDLC, requisitos, arquitetura, contextos, invariantes, segurança, HTTP e contratos. Os documentos históricos da Fase 01 que dizem que os materiais não existiam descrevem outro momento e foram preservados.

Para ler os PDFs, `pypdf 7.3.1` foi instalado somente em uma pasta temporária, a partir de pacote em cache. Não integra as dependências da aplicação nem o ambiente virtual. Não serão versionados os PDFs, slides ou transcrições integrais.

LM Studio: `/api/v0/models` e `/v1/models` responderam. Os três modelos estavam descarregados. Não houve chamada de geração, carregamento ou download. [Listagem inicial](evidencias/lmstudio-modelos-inicial.json).
