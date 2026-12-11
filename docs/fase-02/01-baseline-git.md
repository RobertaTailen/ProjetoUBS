# 02.1 — Baseline e controle de versão

| Item | Valor |
|---|---|
| Commit de baseline (branch `main`) | `c739705` |
| Arquivos versionados | 89 |
| Branch de trabalho | `fix/critical-stabilization` |
| Remotos | nenhum; sem push, sem merge, sem publicação |
| Ambiente | Windows 11, Python 3.13.14, `.venv` existente (não recriado) |
| Testes na baseline | 65 aprovados |
| Cobertura de `app/` na baseline | 91% (1.069 instruções, 91 não executadas) |
| `pip check` | sem conflitos |

## Fora do versionamento

- `.venv/`, caches, `*.db` e variantes, `.env`, chaves e logs (`.gitignore`).
- `formacao/`: material de curso de terceiros, ignorado.
- `projeto-original/`: **não versionada** e não alterada. Contém o SRS, o protótipo e o material original. Cabe ao responsável decidir se entra no repositório.

## Cuidados tomados

- Um token descartável presente em `docs/fase-01/evidencias/funcional.txt` foi ocultado antes do primeiro commit.
- A identidade do Git foi configurada somente neste repositório (`user.name`, `user.email`, `core.autocrlf=false`); nenhuma configuração global foi alterada.
- Os bancos originais não foram abertos para escrita. Testes de compatibilidade usaram **cópias**.

| Banco original | SHA-256 no início e no fim |
|---|---|
| `agendaubs_v2.db` | `922C250F83DB8D5DE4A5F40EF539358C0435E28541608B8C0D077F19599741D4` |
| `agendaubs_v2.db.backup-20261210-192005` | `707BEE67AC77FF1F646306BD9A4E02AFECACDA2DAA3A6B37414F290836CD68F1` |
