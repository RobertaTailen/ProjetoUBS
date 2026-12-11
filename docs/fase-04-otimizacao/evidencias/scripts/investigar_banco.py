"""Somente metadados; abre o banco original em URI estritamente somente leitura."""
import hashlib
import json
import sqlite3
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]
p = RAIZ/"agendaubs_v2.db"
antes = hashlib.sha256(p.read_bytes()).hexdigest()
c = sqlite3.connect(p.as_uri()+"?mode=ro&immutable=1", uri=True)
try:
    nomes = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    r = {"sha256": antes, "integridade": c.execute("PRAGMA integrity_check").fetchone()[0],
        "contagens": {n: c.execute('SELECT count(*) FROM "'+n.replace('"', '""')+'"').fetchone()[0] for n in nomes},
        "auditoria_recente": c.execute("SELECT quando,acao,entidade FROM auditoria ORDER BY id DESC LIMIT 15").fetchall()}
finally:
    c.close()
r["investigacao_nao_alterou_bytes"] = hashlib.sha256(p.read_bytes()).hexdigest() == antes
(Path(__file__).resolve().parents[1]/"investigacao-banco.json").write_text(json.dumps(r, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print(json.dumps(r, ensure_ascii=False, indent=2))
