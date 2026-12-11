"""Agenda, vagas e ciclo de vida da consulta (RN-01 a RN-08)."""
import secrets
import sqlite3
from datetime import datetime

from .. import regras as R
from ..comum import ErroNegocio, auditar, dt, iso, obter
from .ofertas import expirar_ofertas, ofertar_vaga
from .tarefas import fechar_tarefas_da_consulta


CONSULTA_SQL = """
SELECT c.*, v.inicio, v.fim, p.nome AS paciente, p.telefone, p.microarea,
       pr.nome AS profissional, pr.tipo AS tipo_profissional
  FROM consultas c
  JOIN vagas v ON v.id = c.vaga_id
  JOIN pacientes p ON p.id = c.paciente_id
  JOIN profissionais pr ON pr.id = v.profissional_id
"""


def consulta_json(row, agora: datetime) -> dict:
    return {
        "id": row["id"], "status": row["status"], "inicio": row["inicio"], "fim": row["fim"],
        "vaga_id": row["vaga_id"], "paciente_id": row["paciente_id"], "paciente": row["paciente"],
        "profissional": row["profissional"], "tipo_profissional": row["tipo_profissional"],
        "canal_origem": row["canal_origem"], "origem_lista_espera": bool(row["origem_lista_espera"]),
        "token": row["token"],
        "pendente_confirmacao": R.pendente_confirmacao(row["status"], dt(row["inicio"]), agora),
    }


def ler_consulta(con, consulta_id: int):
    row = con.execute(CONSULTA_SQL + " WHERE c.id = ?", (consulta_id,)).fetchone()
    if row is None:
        raise ErroNegocio(404, "consulta-nao-encontrada", "Consulta não encontrada",
                          f"Não existe consulta com id {consulta_id}.")
    return row


def criar_consulta(con, *, vaga_id, paciente_id, canal_origem, agora, ator,
                   idem_key=None, oferta_id=None):
    """RF-010 / RF-011 / RF-020 / RNF-INT-02. Devolve (consulta_id, criada?)."""
    if idem_key:
        existente = con.execute("SELECT id, paciente_id, vaga_id FROM consultas WHERE idempotency_key = ?", (idem_key,)).fetchone()
        if existente:
            if existente["paciente_id"] != paciente_id or existente["vaga_id"] != vaga_id:
                raise ErroNegocio(409, "chave-reutilizada", "Chave reutilizada", "Use uma nova chave para outra operação.")
            return existente["id"], False

    if oferta_id is None:
        expirar_ofertas(con, agora, "sistema")      # AU-10: não depender do job periódico
    vaga = obter(con, "vagas", vaga_id, "vaga")
    obter(con, "pacientes", paciente_id, "paciente")
    prof = obter(con, "profissionais", vaga["profissional_id"], "profissional")
    inicio = dt(vaga["inicio"])

    if inicio <= agora:  # RN-03
        raise ErroNegocio(422, "vaga-no-passado", "Vaga já passou", "Só é possível agendar em vagas futuras.")

    ocupada = con.execute(
        "SELECT 1 FROM consultas WHERE vaga_id = ? AND status IN ('AGENDADA','CONFIRMADA')", (vaga_id,)
    ).fetchone()
    if ocupada:  # RN-01
        raise ErroNegocio(409, "vaga-ocupada", "Vaga ocupada", "Esta vaga já tem uma consulta ativa.")

    reservada = con.execute(
        "SELECT id FROM ofertas WHERE vaga_id = ? AND status = 'PENDENTE' AND id IS NOT ?", (vaga_id, oferta_id)
    ).fetchone()
    if reservada:
        raise ErroNegocio(409, "vaga-reservada", "Vaga reservada",
                          "Esta vaga está oferecida a um paciente da lista de espera.")

    duplicada = con.execute(
        """SELECT 1 FROM consultas c JOIN vagas v ON v.id = c.vaga_id
             JOIN profissionais pr ON pr.id = v.profissional_id
            WHERE c.paciente_id = ? AND c.status IN ('AGENDADA','CONFIRMADA')
              AND pr.tipo = ? AND substr(v.inicio, 1, 10) = ?""",
        (paciente_id, prof["tipo"], vaga["inicio"][:10]),
    ).fetchone()
    if duplicada:  # RN-02
        raise ErroNegocio(409, "consulta-duplicada-no-dia", "Consulta duplicada",
                          f"O paciente já tem consulta ativa com {prof['tipo']} neste dia.")

    try:
        cur = con.execute(
            """INSERT INTO consultas (vaga_id, paciente_id, status, canal_origem, origem_lista_espera,
                                      token, idempotency_key, criada_em)
               VALUES (?,?,?,?,?,?,?,?)""",
            (vaga_id, paciente_id, R.AGENDADA, canal_origem, 1 if oferta_id else 0,
             secrets.token_urlsafe(16), idem_key, iso(agora)),
        )
    except sqlite3.IntegrityError:  # corrida entre duas requisições: o índice único protege a RN-01
        raise ErroNegocio(409, "vaga-ocupada", "Vaga ocupada", "Esta vaga acabou de ser ocupada.")

    consulta_id = cur.lastrowid
    for tipo, quando in R.horarios_lembrete(inicio, agora):  # RF-020 / RN-04
        con.execute("INSERT INTO lembretes (consulta_id, tipo, programado_para) VALUES (?,?,?)",
                    (consulta_id, tipo, iso(quando)))
    auditar(con, agora, ator, "AGENDAR", "consulta", consulta_id, f"vaga={vaga_id} paciente={paciente_id}")
    return consulta_id, True


def cancelar_consulta(con, consulta_id, agora, ator, resultado="cancelou"):
    """RF-030: cancela, libera a vaga e dispara a oferta à lista de espera."""
    c = ler_consulta(con, consulta_id)
    if not R.pode_transicionar(c["status"], R.CANCELADA):
        raise ErroNegocio(409, "transicao-invalida", "Transição inválida",
                          f"Consulta {c['status']} não pode ser cancelada.")
    if dt(c["inicio"]) <= agora:    # AU-17: depois do horário, registre presença ou falta (RN-07/08)
        raise ErroNegocio(422, "consulta-passada", "Consulta já passou", "Registre presença ou falta.")
    con.execute("UPDATE consultas SET status = ?, cancelada_em = ? WHERE id = ?",
                (R.CANCELADA, iso(agora), consulta_id))
    con.execute("UPDATE lembretes SET status = 'CANCELADO' WHERE consulta_id = ? AND status = 'PENDENTE'",
                (consulta_id,))
    auditar(con, agora, ator, "CANCELAR", "consulta", consulta_id)
    fechar_tarefas_da_consulta(con, consulta_id, agora, ator, resultado)     # AU-15
    return ofertar_vaga(con, c["vaga_id"], agora, ator)


def confirmar_consulta(con, consulta_id, agora, ator) -> bool:
    """RF-021: confirma (idempotente). Devolve False se a consulta não pode ser confirmada."""
    c = ler_consulta(con, consulta_id)
    if c["status"] == R.CONFIRMADA:
        return True
    if not R.pode_transicionar(c["status"], R.CONFIRMADA) or dt(c["inicio"]) <= agora:
        return False
    con.execute("UPDATE consultas SET status = ?, confirmada_em = ? WHERE id = ?", (R.CONFIRMADA, iso(agora), consulta_id))
    auditar(con, agora, ator, "CONFIRMAR", "consulta", consulta_id)
    return True


def remarcar_consulta(con, cid, vaga_id, agora, ator):
    """Transação única: falha na nova reserva desfaz o cancelamento original."""
    c = ler_consulta(con, cid)
    if c["status"] not in R.ATIVOS or dt(c["inicio"]) <= agora:
        raise ErroNegocio(409, "consulta-inativa", "Consulta indisponível", "Só consultas futuras e ativas podem ser remarcadas.")
    v = obter(con, "vagas", vaga_id, "vaga")
    p = obter(con, "profissionais", v["profissional_id"], "profissional")
    if vaga_id == c["vaga_id"] or p["tipo"] != c["tipo_profissional"]:
        raise ErroNegocio(422, "vaga-incompativel", "Vaga incompatível", "Escolha outro horário do mesmo tipo de atendimento.")
    oferta = cancelar_consulta(con, cid, agora, ator, "remarcou")
    canal = "remoto" if ator.startswith("paciente:") else "recepcao"
    nova, _ = criar_consulta(con, vaga_id=vaga_id, paciente_id=c["paciente_id"], canal_origem=canal, agora=agora, ator=ator)
    fechar_tarefas_da_consulta(con, cid, agora, ator, "remarcou")
    auditar(con, agora, ator, "REMARCAR", "consulta", nova, f"consulta_anterior={cid}")
    return nova, oferta


def abrir_agenda(con, dados, agora, ator):
    obter(con, "profissionais", dados.profissional_id, "profissional")
    try:
        vagas = R.gerar_vagas(dados.data, dados.inicio, dados.fim, dados.duracao_min)
    except ValueError:
        raise ErroNegocio(422, "dados-invalidos", "Dados inválidos", "Data ou horário inexistente.")
    if not vagas:
        raise ErroNegocio(422, "agenda-vazia", "Agenda vazia", "O período não comporta nenhuma vaga.")
    criadas = 0
    for ini, fim in vagas:
        cur = con.execute("INSERT OR IGNORE INTO vagas (profissional_id, inicio, fim) VALUES (?,?,?)",
                          (dados.profissional_id, iso(ini), iso(fim)))
        criadas += cur.rowcount
    auditar(con, agora, ator, "ABRIR_AGENDA", "profissional", dados.profissional_id,
            f"{dados.data} {dados.inicio}-{dados.fim} ({criadas} vagas)")
    return {"profissional_id": dados.profissional_id, "data": dados.data,
            "vagas_criadas": criadas, "vagas_ja_existentes": len(vagas) - criadas}


def listar_vagas(con, data, tipo, livres, agora, *, expirar=True, limite=None, turno="todos"):
    if expirar:
        expirar_ofertas(con, agora, "sistema")          # AU-10; ferramentas usam snapshot sem mutações
    rows = con.execute(
        """SELECT v.*, pr.nome AS profissional, pr.tipo,
                  EXISTS (SELECT 1 FROM consultas c WHERE c.vaga_id = v.id
                           AND c.status IN ('AGENDADA','CONFIRMADA')) AS ocupada,
                  EXISTS (SELECT 1 FROM ofertas o WHERE o.vaga_id = v.id AND o.status = 'PENDENTE'
                           AND o.expira_em > ?) AS reservada
             FROM vagas v JOIN profissionais pr ON pr.id = v.profissional_id
            WHERE substr(v.inicio,1,10) = ? AND (? IS NULL OR pr.tipo = ?)
              AND (? = 0 OR (NOT ocupada AND NOT reservada AND v.inicio > ?))
              AND (? = 'todos' OR (? = 'manha' AND substr(v.inicio,12,2) < '12')
                   OR (? = 'tarde' AND substr(v.inicio,12,2) >= '12'))
            ORDER BY v.inicio, pr.nome LIMIT ?""",
        (iso(agora), data, tipo, tipo, int(livres), iso(agora), turno, turno, turno, limite if limite is not None else -1),
    ).fetchall()
    saida = []
    for r in rows:
        livre = not r["ocupada"] and not r["reservada"] and dt(r["inicio"]) > agora
        if livres and not livre:
            continue
        saida.append({"id": r["id"], "inicio": r["inicio"], "fim": r["fim"], "profissional_id": r["profissional_id"],
                      "profissional": r["profissional"], "tipo": r["tipo"], "livre": livre,
                      "reservada_lista_espera": bool(r["reservada"])})
    return saida


def consultas_do_dia(con, data, status, pendentes, agora):
    rows = con.execute(CONSULTA_SQL + " WHERE substr(v.inicio,1,10) = ? AND (? IS NULL OR c.status = ?)"
                       " ORDER BY v.inicio", (data, status, status)).fetchall()
    itens = [consulta_json(r, agora) for r in rows]
    return [i for i in itens if i["pendente_confirmacao"]] if pendentes else itens


def registrar_presenca(con, consulta_id, compareceu, agora, ator):
    c = ler_consulta(con, consulta_id)
    novo = R.COMPARECEU if compareceu else R.FALTOU
    if not R.pode_transicionar(c["status"], novo):
        raise ErroNegocio(409, "transicao-invalida", "Transição inválida",
                          f"Consulta {c['status']} não pode virar {novo}.")
    if not R.pode_registrar(compareceu, dt(c["inicio"]), agora):  # RN-07
        raise ErroNegocio(422, "fora-do-horario", "Fora do horário",
                          "Presença só a partir de 30 min antes; falta só depois do horário da consulta.")
    con.execute("UPDATE consultas SET status = ? WHERE id = ?", (novo, consulta_id))
    auditar(con, agora, ator, novo, "consulta", consulta_id)
    fechar_tarefas_da_consulta(con, consulta_id, agora, ator, novo.lower())    # AU-15
    return consulta_json(ler_consulta(con, consulta_id), agora)


def consulta_por_token(con, token: str):
    row = con.execute("SELECT id FROM consultas WHERE token = ?", (token,)).fetchone()
    if row is None:
        raise ErroNegocio(404, "link-invalido", "Link inválido", "Este link de confirmação não existe.")
    return ler_consulta(con, row["id"])


def responder_pelo_link(con, token, acao, agora):
    c = consulta_por_token(con, token)
    if dt(c["inicio"]) <= agora:
        raise ErroNegocio(422, "consulta-passada", "Consulta já passou", "Não é mais possível responder.")
    oferta = None
    if acao == "confirmar":
        if not confirmar_consulta(con, c["id"], agora, "paciente:link"):  # idempotente
            raise ErroNegocio(409, "transicao-invalida", "Transição inválida",
                              f"Consulta {c['status']} não pode ser confirmada.")
        fechar_tarefas_da_consulta(con, c["id"], agora, "paciente:link", "confirmou")
    else:
        oferta = cancelar_consulta(con, c["id"], agora, "paciente:link")
        fechar_tarefas_da_consulta(con, c["id"], agora, "paciente:link", "cancelou")
    atual = ler_consulta(con, c["id"])
    return {"id": atual["id"], "status": atual["status"], "inicio": atual["inicio"],
            "paciente": R.primeiro_nome(atual["paciente"]), "vaga_oferecida_a_lista_espera": oferta is not None}


def dados_do_link(con, token):
    """Somente o mínimo necessário para a tela do paciente sem login."""
    c = consulta_por_token(con, token)
    return {"paciente": R.primeiro_nome(c["paciente"]), "inicio": c["inicio"], "status": c["status"],
            "unidade": R.NOME_UNIDADE}


def consulta_publica(row, agora) -> dict:
    """Visão do paciente e do profissional: sem o token do link."""
    d = consulta_json(row, agora)
    d.pop("token", None)
    return d


def consulta_propria(con, paciente_id: int, consulta_id: int):
    c = ler_consulta(con, consulta_id)
    if c["paciente_id"] != paciente_id:
        raise ErroNegocio(404, "consulta-nao-encontrada", "Consulta não encontrada", "Consulta indisponível.")
    return c


def acao_do_paciente(con, paciente_id: int, consulta_id: int, acao: str, agora, ator):
    c = consulta_propria(con, paciente_id, consulta_id)
    if dt(c["inicio"]) <= agora or acao not in ("confirmar", "cancelar"):
        raise ErroNegocio(422, "acao-invalida", "Ação indisponível", "Escolha uma consulta futura e uma ação válida.")
    if acao == "confirmar":
        if not confirmar_consulta(con, consulta_id, agora, ator):
            raise ErroNegocio(409, "consulta-inativa", "Consulta indisponível", "Não pode confirmar.")
    else:
        cancelar_consulta(con, consulta_id, agora, ator)
    fechar_tarefas_da_consulta(con, consulta_id, agora, ator, "confirmou" if acao == "confirmar" else "cancelou")
    return consulta_publica(ler_consulta(con, consulta_id), agora)


def consultas_do_paciente(con, paciente_id: int, agora, *, limite=None, somente_futuras=False) -> list[dict]:
    filtro = " AND c.status IN ('AGENDADA','CONFIRMADA') AND v.inicio>?" if somente_futuras else ""
    args = (paciente_id, iso(agora), limite) if somente_futuras else (paciente_id, limite)
    rows = con.execute(CONSULTA_SQL + " WHERE c.paciente_id=?" + filtro +
                       " ORDER BY v.inicio DESC LIMIT ?", args[:-1] + (limite if limite is not None else -1,)).fetchall()
    return [consulta_publica(c, agora) for c in rows]


def agenda_do_profissional(con, profissional_id: int, data: str, agora, *, limite=None) -> list[dict]:
    rows = con.execute(CONSULTA_SQL + " WHERE v.profissional_id=? AND substr(v.inicio,1,10)=? ORDER BY v.inicio LIMIT ?",
                       (profissional_id, data, limite if limite is not None else -1))
    return [consulta_publica(c, agora) for c in rows]


def proxima_consulta(con, paciente_id: int, agora) -> dict | None:
    row = con.execute(
        CONSULTA_SQL + " WHERE c.paciente_id=? AND c.status IN (?,?) AND v.inicio>? ORDER BY v.inicio LIMIT 1",
        (paciente_id, *R.ATIVOS, agora.isoformat())).fetchone()
    return dict(row) if row else None


def contar_no_historico(con, paciente_id: int, status: str, agora) -> int:
    return con.execute(
        "SELECT COUNT(*) FROM consultas c JOIN vagas v ON v.id=c.vaga_id "
        "WHERE c.paciente_id=? AND c.status=? AND v.inicio<=?", (paciente_id, status, agora.isoformat())).fetchone()[0]
