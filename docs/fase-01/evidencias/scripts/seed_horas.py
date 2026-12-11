"""Executa o seed em memória para cada hora de uma semana, para achar falhas dependentes do horário."""
import os
import sys
from collections import Counter
from datetime import datetime, timedelta

sys.path.insert(0, os.getcwd())
from app import auth, db
from app.seed import popular

auth.ITERACOES = 1  # só neste processo, para não gastar tempo com hash
falhas = Counter()
exemplo = {}
inicio = datetime(2026, 12, 7, 0, 5)
for h in range(7 * 24):
    t = inicio + timedelta(hours=h)
    con = db.conectar(":memory:")
    con.executescript(db.ESQUEMA)
    try:
        popular(con, t)
    except Exception as e:
        chave = f"{type(e).__name__}: {getattr(e, 'titulo', e)}"
        falhas[chave] += 1
        exemplo.setdefault(chave, []).append(t.strftime("%a %H:%M"))
    con.close()
print("execuções: 168 | falhas:", sum(falhas.values()))
for k, n in falhas.items():
    print(f"  {k} x{n}: {exemplo[k][:12]}")
