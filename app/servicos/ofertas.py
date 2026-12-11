"""Oferta de vaga liberada à lista de espera (RF-031)."""
from datetime import timedelta

from .. import regras as R
from ..comum import auditar, dt, iso


def ofertar_vaga(con, vaga_id, agora, ator):
    """RF-031: oferece a vaga ao primeiro compatível da lista de espera (RN-05, RN-06)."""
    vaga = con.execute(
        "SELECT v.*, pr.tipo FROM vagas v JOIN profissionais pr ON pr.id = v.profissional_id WHERE v.id = ?",
        (vaga_id,),
    ).fetchone()
    if not R.oferece_para_lista_espera(dt(vaga["inicio"]), agora):
        return None
    if con.execute("SELECT 1 FROM consultas WHERE vaga_id = ? AND status IN ('AGENDADA','CONFIRMADA') "
                   "UNION ALL SELECT 1 FROM ofertas WHERE vaga_id = ? AND status = 'PENDENTE'",
                   (vaga_id, vaga_id)).fetchone():
        return None          # AU-10: nunca ofertar vaga já ocupada ou já ofertada
    candidato = con.execute(
        """SELECT le.* FROM lista_espera le
            WHERE le.status = 'AGUARDANDO' AND le.tipo_profissional = ?
              AND NOT EXISTS (SELECT 1 FROM ofertas o WHERE o.lista_espera_id = le.id AND o.vaga_id = ?)
              AND NOT EXISTS (SELECT 1 FROM consultas c JOIN vagas v ON v.id = c.vaga_id
                               JOIN profissionais pr ON pr.id = v.profissional_id
                              WHERE c.paciente_id = le.paciente_id AND c.status IN ('AGENDADA','CONFIRMADA')
                                AND pr.tipo = le.tipo_profissional AND v.inicio > ? AND v.inicio <= ?)
            ORDER BY le.prioridade, le.entrou_em, le.id
            LIMIT 1""",
        (vaga["tipo"], vaga_id, iso(agora), vaga["inicio"]),
    ).fetchone()
    if candidato is None:
        return None
    expira = agora + timedelta(hours=R.VALIDADE_OFERTA_H)
    cur = con.execute(
        "INSERT INTO ofertas (lista_espera_id, vaga_id, ofertada_em, expira_em) VALUES (?,?,?,?)",
        (candidato["id"], vaga_id, iso(agora), iso(expira)),
    )
    con.execute("UPDATE lista_espera SET status = 'OFERTADO' WHERE id = ?", (candidato["id"],))
    auditar(con, agora, ator, "OFERTAR", "oferta", cur.lastrowid,
            f"vaga={vaga_id} lista_espera={candidato['id']}")
    return cur.lastrowid


def expirar_ofertas(con, agora, ator) -> int:
    vencidas = con.execute(
        "SELECT * FROM ofertas WHERE status = 'PENDENTE' AND expira_em <= ?", (iso(agora),)
    ).fetchall()
    for o in vencidas:
        con.execute("UPDATE ofertas SET status = 'EXPIRADA' WHERE id = ?", (o["id"],))
        con.execute("UPDATE lista_espera SET status = 'AGUARDANDO' WHERE id = ?", (o["lista_espera_id"],))
        auditar(con, agora, ator, "EXPIRAR_OFERTA", "oferta", o["id"])
        ofertar_vaga(con, o["vaga_id"], agora, ator)
    return len(vencidas)


def oferta_json(con, oferta_id):
    o = con.execute(
        """SELECT o.*, p.nome AS paciente, v.inicio, pr.nome AS profissional, pr.tipo AS tipo_profissional
             FROM ofertas o JOIN lista_espera le ON le.id = o.lista_espera_id
             JOIN pacientes p ON p.id = le.paciente_id JOIN vagas v ON v.id = o.vaga_id
             JOIN profissionais pr ON pr.id = v.profissional_id WHERE o.id = ?""",
        (oferta_id,),
    ).fetchone()
    return dict(o) if o else None
