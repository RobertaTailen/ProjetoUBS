"""Lista de espera: entrada, consulta, aceite e recusa (RN-05, RN-06)."""
from ..comum import ErroNegocio, auditar, dt, iso, obter
from .agendamento import consulta_json, criar_consulta, ler_consulta
from .ofertas import expirar_ofertas, oferta_json, ofertar_vaga


def entrar_na_lista(con, dados, agora, ator):
    obter(con, "pacientes", dados.paciente_id, "paciente")
    ja = con.execute(
        "SELECT 1 FROM lista_espera WHERE paciente_id = ? AND tipo_profissional = ? "
        "AND status IN ('AGUARDANDO','OFERTADO')", (dados.paciente_id, dados.tipo_profissional),
    ).fetchone()
    if ja:
        raise ErroNegocio(409, "ja-na-lista", "Já está na lista",
                          "O paciente já aguarda vaga para este tipo de profissional.")
    cur = con.execute(
        "INSERT INTO lista_espera (paciente_id, tipo_profissional, prioridade, entrou_em) VALUES (?,?,?,?)",
        (dados.paciente_id, dados.tipo_profissional, dados.prioridade, iso(agora)),
    )
    auditar(con, agora, ator, "ENTRAR_LISTA", "lista_espera", cur.lastrowid)
    return dict(obter(con, "lista_espera", cur.lastrowid, "registro"))


def ver_lista(con, tipo, agora):
    expirar_ofertas(con, agora, "sistema")          # AU-10
    rows = con.execute(
        """SELECT le.*, p.nome AS paciente,
                  (SELECT o.id FROM ofertas o WHERE o.lista_espera_id = le.id AND o.status = 'PENDENTE') AS oferta_id
             FROM lista_espera le JOIN pacientes p ON p.id = le.paciente_id
            WHERE le.status IN ('AGUARDANDO','OFERTADO') AND (? IS NULL OR le.tipo_profissional = ?)
            ORDER BY le.tipo_profissional, le.prioridade, le.entrou_em, le.id""",
        (tipo, tipo),
    ).fetchall()
    return [dict(r) for r in rows]


def ler_oferta(con, oferta_id):
    o = oferta_json(con, oferta_id)
    if o is None:
        raise ErroNegocio(404, "oferta-nao-encontrada", "Oferta não encontrada", f"Oferta {oferta_id} não existe.")
    return o


def _oferta_pendente(con, oferta_id, agora):
    o = obter(con, "ofertas", oferta_id, "oferta")
    if o["status"] != "PENDENTE" or dt(o["expira_em"]) <= agora:
        raise ErroNegocio(409, "oferta-indisponivel", "Oferta indisponível",
                          "A oferta já foi respondida ou expirou.")
    return o


def aceitar_oferta(con, oferta_id, agora, ator):
    o = _oferta_pendente(con, oferta_id, agora)
    le = obter(con, "lista_espera", o["lista_espera_id"], "registro")
    consulta_id, _ = criar_consulta(con, vaga_id=o["vaga_id"], paciente_id=le["paciente_id"],
                                    canal_origem="remoto", agora=agora, ator=ator, oferta_id=oferta_id)
    con.execute("UPDATE ofertas SET status = 'ACEITA' WHERE id = ?", (oferta_id,))
    con.execute("UPDATE lista_espera SET status = 'ATENDIDO' WHERE id = ?", (le["id"],))
    auditar(con, agora, ator, "ACEITAR_OFERTA", "oferta", oferta_id, f"consulta={consulta_id}")
    return consulta_json(ler_consulta(con, consulta_id), agora)


def recusar_oferta(con, oferta_id, agora, ator):
    o = _oferta_pendente(con, oferta_id, agora)
    con.execute("UPDATE ofertas SET status = 'RECUSADA' WHERE id = ?", (oferta_id,))
    con.execute("UPDATE lista_espera SET status = 'AGUARDANDO' WHERE id = ?", (o["lista_espera_id"],))
    auditar(con, agora, ator, "RECUSAR_OFERTA", "oferta", oferta_id)
    proxima = ofertar_vaga(con, o["vaga_id"], agora, ator)
    return {"recusada": oferta_id, "proxima_oferta": oferta_json(con, proxima) if proxima else None}


def lista_do_paciente(con, paciente_id: int, agora) -> list[dict]:
    return [dict(r) for r in con.execute(
        '''SELECT le.id,le.tipo_profissional,le.status,o.id AS oferta_id,o.expira_em,v.inicio
             FROM lista_espera le LEFT JOIN ofertas o ON o.lista_espera_id=le.id AND o.status='PENDENTE' AND o.expira_em>?
             LEFT JOIN vagas v ON v.id=o.vaga_id WHERE le.paciente_id=? AND le.status IN ('AGUARDANDO','OFERTADO')''',
        (agora.isoformat(), paciente_id))]


def responder_oferta_do_paciente(con, paciente_id: int, oferta_id: int, acao: str, agora, ator) -> dict:
    row = con.execute("SELECT le.paciente_id FROM ofertas o JOIN lista_espera le ON le.id=o.lista_espera_id WHERE o.id=?",
                      (oferta_id,)).fetchone()
    if not row or row["paciente_id"] != paciente_id:
        raise ErroNegocio(404, "oferta-nao-encontrada", "Oferta indisponível", "Oferta não encontrada.")
    if acao == "aceite":
        consulta = aceitar_oferta(con, oferta_id, agora, ator)
        consulta.pop("token", None)
        return consulta
    if acao == "recusa":
        recusar_oferta(con, oferta_id, agora, ator)
        return {"status": "RECUSADA"}
    raise ErroNegocio(422, "acao-invalida", "Ação inválida", "Use aceite ou recusa.")
