import re
import sqlite3
import sys
from pathlib import Path

for arq in sys.argv[1:]:
    p = Path(arq).resolve()
    con = sqlite3.connect(p.as_uri() + "?mode=ro&immutable=1", uri=True)
    print("==", p.name, p.stat().st_size)
    print(" integrity:", con.execute("PRAGMA integrity_check").fetchone()[0],
          "| fk_violations:", len(con.execute("PRAGMA foreign_key_check").fetchall()),
          "| journal:", con.execute("PRAGMA journal_mode").fetchone()[0])
    for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall():
        print(f"  {t}: {con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]}")
    print(" usuarios:", con.execute("SELECT login, perfil FROM usuarios").fetchall())
    if con.execute("SELECT 1 FROM sqlite_master WHERE name='pacientes'").fetchone():
        tot = con.execute("SELECT COUNT(*) FROM pacientes").fetchone()[0]
        sint = con.execute("SELECT COUNT(*) FROM pacientes WHERE cns LIKE '7000000000000%' AND telefone LIKE '1199990%'").fetchone()[0]
        print(f" pacientes no padrao sintetico do seed: {sint}/{tot}")
    con.close()
