"""Lista de espera: entrada, consulta, aceite e recusa (RN-05, RN-06)."""
from ..comum import ErroNegocio, auditar, dt, iso, obter
from .agendamento import cancelar_consulta, consulta_json, criar_consulta, ler_consulta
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
    vaga = obter(con, "vagas", o["vaga_id"], "vaga")
    profissional = obter(con, "profissionais", vaga["profissional_id"], "profissional")
    if le["status"] != "OFERTADO" or profissional["tipo"] != le["tipo_profissional"]:
        raise ErroNegocio(409, "oferta-incompativel", "Oferta incompatível", "Procure a recepção.")
    anteriores = con.execute(
        "SELECT c.id, v.inicio FROM consultas c JOIN vagas v ON v.id=c.vaga_id "
        "JOIN profissionais p ON p.id=v.profissional_id "
        "WHERE c.paciente_id=? AND c.status IN ('AGENDADA','CONFIRMADA') AND p.tipo=? AND v.inicio>?",
        (le["paciente_id"], le["tipo_profissional"], iso(agora))).fetchall()
    if len(anteriores) > 1:
        raise ErroNegocio(409, "antecipacao-ambigua", "Mais de uma consulta equivalente",
                          "A recepção precisa identificar a consulta a substituir.")
    anterior = anteriores[0] if anteriores else None
    if anterior and dt(vaga["inicio"]) >= dt(anterior["inicio"]):
        raise ErroNegocio(409, "vaga-nao-antecipa", "Vaga não antecipa a consulta",
                          "A consulta atual foi preservada. Escolha uma oferta anterior.")
    # O savepoint também protege chamadas de serviço cujo chamador trate a exceção.
    con.execute("SAVEPOINT aceite_antecipacao")
    try:
        con.execute("UPDATE ofertas SET status = 'ACEITA' WHERE id = ?", (oferta_id,))
        con.execute("UPDATE lista_espera SET status = 'ATENDIDO' WHERE id = ?", (le["id"],))
        if anterior:
            cancelar_consulta(con, anterior["id"], agora, ator, "remarcou")
        consulta_id, _ = criar_consulta(con, vaga_id=o["vaga_id"], paciente_id=le["paciente_id"],
                                        canal_origem="remoto", agora=agora, ator=ator, oferta_id=oferta_id)
        if anterior:
            auditar(con, agora, ator, "ANTECIPAR", "consulta", consulta_id,
                    f"consulta_anterior={anterior['id']} oferta={oferta_id}")
        auditar(con, agora, ator, "ACEITAR_OFERTA", "oferta", oferta_id, f"consulta={consulta_id}")
    except Exception:
        con.execute("ROLLBACK TO aceite_antecipacao")
        con.execute("RELEASE aceite_antecipacao")
        raise
    con.execute("RELEASE aceite_antecipacao")
    return consulta_json(ler_consulta(con, consulta_id), agora)


def recusar_oferta(con, oferta_id, agora, ator):
    o = _oferta_pendente(con, oferta_id, agora)
    con.execute("UPDATE ofertas SET status = 'RECUSADA' WHERE id = ?", (oferta_id,))
    con.execute("UPDATE lista_espera SET status = 'AGUARDANDO' WHERE id = ?", (o["lista_espera_id"],))
    auditar(con, agora, ator, "RECUSAR_OFERTA", "oferta", oferta_id)
    proxima = ofertar_vaga(con, o["vaga_id"], agora, ator)
    return {"recusada": oferta_id, "proxima_oferta": oferta_json(con, proxima) if proxima else None}


def lista_do_paciente(con, paciente_id: int, agora, *, limite=None) -> list[dict]:
    return [dict(r) for r in con.execute(
        '''SELECT le.id,le.tipo_profissional,le.status,o.id AS oferta_id,o.expira_em,v.inicio
             FROM lista_espera le LEFT JOIN ofertas o ON o.lista_espera_id=le.id AND o.status='PENDENTE' AND o.expira_em>?
             LEFT JOIN vagas v ON v.id=o.vaga_id WHERE le.paciente_id=? AND le.status IN ('AGUARDANDO','OFERTADO')
             ORDER BY le.id LIMIT ?''',
        (agora.isoformat(), paciente_id, limite if limite is not None else -1))]


def ofertas_disponiveis_do_paciente(con, paciente_id, agora, limite):
    """Snapshot sem expirar ou reservar: só ofertas próprias, válidas e sem consulta ocupando a vaga."""
    return [dict(r) for r in con.execute(
        "SELECT v.inicio,o.expira_em,pr.tipo AS tipo_profissional FROM ofertas o "
        "JOIN lista_espera le ON le.id=o.lista_espera_id JOIN vagas v ON v.id=o.vaga_id "
        "JOIN profissionais pr ON pr.id=v.profissional_id "
        "WHERE le.paciente_id=? AND le.status='OFERTADO' AND pr.tipo=le.tipo_profissional "
        "AND o.status='PENDENTE' AND o.expira_em>? AND v.inicio>? "
        "AND NOT EXISTS(SELECT 1 FROM consultas c WHERE c.vaga_id=v.id AND c.status IN ('AGENDADA','CONFIRMADA')) "
        "ORDER BY v.inicio LIMIT ?", (paciente_id, iso(agora), iso(agora), limite))]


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
