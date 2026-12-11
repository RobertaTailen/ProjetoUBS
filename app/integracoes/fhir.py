"""Fachada FHIR R4 (somente leitura) — RNF-INT-03 / ADR-05.

Traduz o modelo interno da agenda para recursos HL7 FHIR R4: Patient, Practitioner,
Schedule, Slot e Appointment. É a "camada anticorrupção" no sentido inverso: quem
integra (e-SUS APS, sistema municipal) fala FHIR e não conhece as tabelas da agenda.
"""
import os

from .. import regras as R

FUSO = "-03:00"
# URI do identificador CNS: ajustar ao NamingSystem oficial do guia da RNDS na integração real
SISTEMA_CNS = os.environ.get("AGENDAUBS_CNS_SYSTEM", "urn:agendaubs:sid:cns")

STATUS_APPOINTMENT = {  # seção 7.5 do SRS
    R.AGENDADA: ("booked", "needs-action"),
    R.CONFIRMADA: ("booked", "accepted"),
    R.COMPARECEU: ("fulfilled", "accepted"),
    R.FALTOU: ("noshow", None),
    R.CANCELADA: ("cancelled", "declined"),
}
NOME_TIPO = {"medico": "Médico", "enfermeiro": "Enfermeiro", "dentista": "Dentista"}


def instante(iso_local: str) -> str:
    return iso_local + FUSO


def operacao_com_erro(codigo: str, diagnostico: str) -> dict:
    return {"resourceType": "OperationOutcome", "issue": [
        {"severity": "error", "code": codigo, "diagnostics": diagnostico}]}


def bundle(recursos: list[dict]) -> dict:
    return {"resourceType": "Bundle", "type": "searchset", "total": len(recursos),
            "entry": [{"fullUrl": f"{r['resourceType']}/{r['id']}", "resource": r} for r in recursos]}


def patient(p) -> dict:
    ident = []
    if p["cns"]:
        ident.append({"system": SISTEMA_CNS, "value": p["cns"]})
    return {"resourceType": "Patient", "id": str(p["id"]), "identifier": ident, "name": [{"text": p["nome"]}],
            "telecom": [{"system": "phone", "value": p["telefone"], "use": "mobile"}]}


def practitioner(pr) -> dict:
    return {"resourceType": "Practitioner", "id": str(pr["id"]), "name": [{"text": pr["nome"]}],
            "qualification": [{"code": {"text": NOME_TIPO[pr["tipo"]]}}]}


def schedule(pr) -> dict:
    return {"resourceType": "Schedule", "id": str(pr["id"]), "active": True,
            "actor": [{"reference": f"Practitioner/{pr['id']}", "display": pr["nome"]}],
            "serviceType": [{"text": NOME_TIPO[pr["tipo"]]}]}


def slot(v) -> dict:
    status = "busy" if v["ocupada"] else "busy-tentative" if v["reservada"] else "free"
    return {"resourceType": "Slot", "id": str(v["id"]), "schedule": {"reference": f"Schedule/{v['profissional_id']}"},
            "status": status, "start": instante(v["inicio"]), "end": instante(v["fim"])}


def appointment(c) -> dict:
    status, part = STATUS_APPOINTMENT[c["status"]]
    paciente = {"actor": {"reference": f"Patient/{c['paciente_id']}", "display": c["paciente"]},
                "required": "required", "status": part or "declined"}
    if c["status"] == R.FALTOU:
        paciente["status"] = "accepted" if c["confirmada_em"] else "needs-action"
    return {"resourceType": "Appointment", "id": str(c["id"]), "status": status,
            "serviceType": [{"text": NOME_TIPO[c["tipo_profissional"]]}],
            "start": instante(c["inicio"]), "end": instante(c["fim"]), "created": instante(c["criada_em"]),
            "slot": [{"reference": f"Slot/{c['vaga_id']}"}],
            "participant": [paciente, {"actor": {"reference": f"Practitioner/{c['profissional_id']}",
                                                 "display": c["profissional"]},
                                       "required": "required", "status": "accepted"}]}


def appointment_espera(le) -> dict:
    """Lista de espera = Appointment com status waitlist (sem horário ainda)."""
    return {"resourceType": "Appointment", "id": f"espera-{le['id']}", "status": "waitlist",
            "serviceType": [{"text": NOME_TIPO[le["tipo_profissional"]]}], "priority": le["prioridade"],
            "created": instante(le["entrou_em"]),
            "participant": [{"actor": {"reference": f"Patient/{le['paciente_id']}", "display": le["paciente"]},
                             "required": "required", "status": "needs-action"}]}


def capacidades(agora_iso: str) -> dict:
    """Declara somente o que as rotas realmente atendem."""
    interacoes = {"Patient": ["read"], "Practitioner": ["read"], "Schedule": ["read"],
                  "Slot": ["read", "search-type"], "Appointment": ["read", "search-type"]}
    return {"resourceType": "CapabilityStatement", "status": "active", "kind": "instance",
            "date": instante(agora_iso), "fhirVersion": "4.0.1",
            "format": ["json"], "software": {"name": "EloSaúde", "version": "2.0.0"},
            "implementation": {"description": "Fachada de leitura em ambiente local de testes"},
            "rest": [{"mode": "server", "resource": [
                {"type": t, "interaction": [{"code": c} for c in codigos]} for t, codigos in interacoes.items()]}]}


# ---------------------------------------------------------------- leituras (somente SELECT)

SQL_CONSULTA = """
SELECT c.*, v.inicio, v.fim, v.profissional_id, p.nome AS paciente, pr.nome AS profissional,
       pr.tipo AS tipo_profissional
  FROM consultas c JOIN vagas v ON v.id = c.vaga_id JOIN pacientes p ON p.id = c.paciente_id
  JOIN profissionais pr ON pr.id = v.profissional_id
"""

SQL_SLOT = """SELECT v.*, EXISTS (SELECT 1 FROM consultas c WHERE c.vaga_id = v.id
                                   AND c.status IN ('AGENDADA','CONFIRMADA')) AS ocupada,
                     EXISTS (SELECT 1 FROM ofertas o WHERE o.vaga_id = v.id AND o.status = 'PENDENTE'
                              AND o.expira_em > ?) AS reservada
                FROM vagas v"""


SQL_ESPERA = "SELECT le.*, p.nome AS paciente FROM lista_espera le JOIN pacientes p ON p.id = le.paciente_id "


def linha(con, tabela: str, id_: int):
    """`tabela` vem sempre de constante do código."""
    return con.execute(f"SELECT * FROM {tabela} WHERE id = ?", (id_,)).fetchone()


def vagas_do_dia(con, data: str, agora_iso: str):
    return con.execute(SQL_SLOT + " WHERE substr(v.inicio,1,10) = ? ORDER BY v.inicio", (agora_iso, data)).fetchall()


def vaga(con, id_: int, agora_iso: str):
    return con.execute(SQL_SLOT + " WHERE v.id = ?", (agora_iso, id_)).fetchone()


def espera(con, id_: int):
    """Só enquanto ainda aguarda: depois de atendida, deixa de ser um item de lista de espera."""
    return con.execute(SQL_ESPERA + "WHERE le.id = ? AND le.status IN ('AGUARDANDO','OFERTADO')", (id_,)).fetchone()


def espera_ativa(con):
    return con.execute(SQL_ESPERA + "WHERE le.status IN ('AGUARDANDO','OFERTADO') "
                       "ORDER BY le.prioridade, le.entrou_em").fetchall()


def consulta(con, id_: int):
    return con.execute(SQL_CONSULTA + " WHERE c.id = ?", (id_,)).fetchone()


def consultas_do_dia(con, data: str):
    return con.execute(SQL_CONSULTA + " WHERE substr(v.inicio,1,10) = ? ORDER BY v.inicio", (data,)).fetchall()
