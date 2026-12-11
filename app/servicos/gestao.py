"""Indicadores, busca ativa, auditoria e carga da base de teste."""
from datetime import date

from .. import regras as R
from ..auth import modo_demo
from ..comum import ErroNegocio, dt, mascarar_telefone
from ..seed import popular
from .agendamento import CONSULTA_SQL


def _periodo(inicio: str, fim: str):
    try:
        date.fromisoformat(inicio), date.fromisoformat(fim)
    except ValueError:      # AU-21: "2027-02-30" tem o formato certo e não existe
        raise ErroNegocio(422, "dados-invalidos", "Dados inválidos", "Data inexistente.")
    return inicio, fim + "T23:59:59"


def indicadores(con, inicio, fim):
    a, b = _periodo(inicio, fim)
    rows = con.execute(CONSULTA_SQL + " WHERE v.inicio BETWEEN ? AND ?", (a, b)).fetchall()
    pres = sum(r["status"] == R.COMPARECEU for r in rows)
    falt = sum(r["status"] == R.FALTOU for r in rows)
    nao_cancel = [r for r in rows if r["status"] != R.CANCELADA]
    confirmadas = sum(r["confirmada_em"] is not None for r in nao_cancel)
    canc_24h = sum(
        r["status"] == R.CANCELADA and r["cancelada_em"]
        and R.oferece_para_lista_espera(dt(r["inicio"]), dt(r["cancelada_em"]))
        for r in rows
    )
    reaproveitadas = sum(bool(r["origem_lista_espera"]) and r["status"] != R.CANCELADA for r in rows)
    reaproveitadas_compareceram = sum(bool(r["origem_lista_espera"]) and r["status"] == R.COMPARECEU for r in rows)
    remotas = sum(r["canal_origem"] == "remoto" for r in rows)
    por_prof = {}
    for r in rows:
        d = por_prof.setdefault(r["profissional"], {"profissional": r["profissional"], "tipo": r["tipo_profissional"],
                                                    "presencas": 0, "faltas": 0})
        d["presencas"] += r["status"] == R.COMPARECEU
        d["faltas"] += r["status"] == R.FALTOU
    for d in por_prof.values():
        d["absenteismo_pct"] = R.absenteismo(d["presencas"], d["faltas"])
    return {
        "periodo": {"inicio": inicio, "fim": fim},
        "consultas": len(rows), "presencas": pres, "faltas": falt,
        "absenteismo_pct": R.absenteismo(pres, falt),
        "confirmacao_pct": R.taxa(confirmadas, len(nao_cancel)),
        "canceladas_com_24h": canc_24h, "vagas_reaproveitadas": reaproveitadas,
        "reaproveitamento_pct": R.taxa(reaproveitadas, canc_24h),
        "vagas_reaproveitadas_com_presenca": reaproveitadas_compareceram,
        "agendamento_remoto_pct": R.taxa(remotas, len(rows)),
        **_indicadores_ofertas(con, a, b),
        **_indicadores_ia(con, a, b),
        "por_profissional": sorted(por_prof.values(), key=lambda d: d["profissional"]),
    }


def _indicadores_ofertas(con, a, b) -> dict:
    """Ofertas à lista de espera para vagas do período. Aceita não é o mesmo que aproveitada com presença."""
    total, aceitas = con.execute(
        "SELECT COUNT(*), COALESCE(SUM(o.status = 'ACEITA'), 0) FROM ofertas o JOIN vagas v ON v.id = o.vaga_id "
        "WHERE v.inicio BETWEEN ? AND ?", (a, b)).fetchone()
    return {"ofertas_feitas": total, "ofertas_aceitas": aceitas}


def _indicadores_ia(con, a, b) -> dict:
    """RF-094: quanto a IA resolveu sozinha e quanto foi para a recepção."""
    ent = con.execute("SELECT acao FROM mensagens WHERE direcao = 'ENTRADA' AND criada_em BETWEEN ? AND ?", (a, b)).fetchall()
    auto = sum(m["acao"] in ("CONFIRMOU", "CANCELOU") for m in ent)
    abertas = con.execute("SELECT COUNT(*) FROM tarefas WHERE status = 'ABERTA'").fetchone()[0]
    return {"mensagens_recebidas": len(ent), "resolvidas_pela_ia_pct": R.taxa(auto, len(ent)), "tarefas_abertas": abertas}


def faltosos(con, inicio, fim, perfil, login):
    a, b = _periodo(inicio, fim)
    # AU-13: o ACS vê apenas as microáreas vinculadas ao próprio login; sem vínculo, nada.
    rows = con.execute(CONSULTA_SQL + " WHERE c.status = 'FALTOU' AND v.inicio BETWEEN ? AND ? "
                       "AND (? <> 'acs' OR p.microarea IN (SELECT microarea FROM acs_microareas WHERE login = ?)) "
                       "ORDER BY v.inicio", (a, b, perfil, login)).fetchall()
    grupos: dict[str, list] = {}
    for r in rows:
        grupos.setdefault(r["microarea"] or "sem microárea", []).append(
            {"paciente": r["paciente"], "telefone": mascarar_telefone(r["telefone"]), "data": r["inicio"],
             "profissional": r["tipo_profissional"]})
    return [{"microarea": k, "faltosos": v} for k, v in sorted(grupos.items())]


def trilha(con, entidade, entidade_id, limit):
    rows = con.execute(
        "SELECT * FROM auditoria WHERE (? IS NULL OR entidade = ?) AND (? IS NULL OR entidade_id = ?) "
        "ORDER BY id DESC LIMIT ?", (entidade, entidade, entidade_id, entidade_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]


def carregar_base_de_teste(con, agora) -> dict:
    if not modo_demo():
        raise ErroNegocio(403, "base-teste-desligada", "Base de teste desativada",
                          "Disponível apenas com AGENDAUBS_DEMO=1.")
    if con.execute("SELECT COUNT(*) FROM profissionais").fetchone()[0]:
        raise ErroNegocio(409, "ja-populado", "Banco já populado",
                          "Apague o arquivo do banco de teste para carregá-lo novamente.")
    return popular(con, agora)


def banco_sem_dados(con) -> bool:
    return not con.execute(
        """SELECT EXISTS(SELECT 1 FROM pacientes)
                  OR EXISTS(SELECT 1 FROM profissionais)
                  OR EXISTS(SELECT 1 FROM vagas)
                  OR EXISTS(SELECT 1 FROM consultas)
                  OR EXISTS(SELECT 1 FROM auditoria)""").fetchone()[0]
