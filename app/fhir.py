"""Fachada FHIR R4 (somente leitura) — RNF-INT-03 / ADR-05.

Traduz o modelo interno da agenda para recursos HL7 FHIR R4: Patient, Practitioner,
Schedule, Slot e Appointment. É a "camada anticorrupção" no sentido inverso: quem
integra (e-SUS APS, sistema municipal) fala FHIR e não conhece as tabelas da agenda.
"""
import os

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from . import regras as R
from .auth import exige
from .main import BANCO, auditar_leitura, relogio

router = APIRouter(prefix="/fhir", tags=["FHIR R4"])
FHIR_JSON = "application/fhir+json"
FUSO = "-03:00"
# URI do identificador CNS: ajustar ao NamingSystem oficial do guia da RNDS na integração real
SISTEMA_CNS = os.environ.get("AGENDAUBS_CNS_SYSTEM", "urn:agendaubs:sid:cns")
LEITORES = exige("gerente", "recepcao", "integracao")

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


def resposta(recurso: dict, status: int = 200) -> JSONResponse:
    return JSONResponse(recurso, status_code=status, media_type=FHIR_JSON)


def nao_encontrado(tipo: str, id_: str) -> JSONResponse:
    return resposta({"resourceType": "OperationOutcome", "issue": [
        {"severity": "error", "code": "not-found", "diagnostics": f"{tipo}/{id_} não encontrado"}]}, 404)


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


SQL_CONSULTA = """
SELECT c.*, v.inicio, v.fim, v.profissional_id, p.nome AS paciente, pr.nome AS profissional,
       pr.tipo AS tipo_profissional
  FROM consultas c JOIN vagas v ON v.id = c.vaga_id JOIN pacientes p ON p.id = c.paciente_id
  JOIN profissionais pr ON pr.id = v.profissional_id
"""


@router.get("/metadata", summary="CapabilityStatement: o que esta fachada FHIR oferece")
def metadata(agora=Depends(relogio)):
    interacoes = {"Patient": ["read"], "Practitioner": ["read"], "Schedule": ["read"],
                  "Slot": ["read", "search-type"], "Appointment": ["read", "search-type"]}
    return resposta({"resourceType": "CapabilityStatement", "status": "active", "kind": "instance",
                     "date": instante(agora.isoformat(timespec="seconds")), "fhirVersion": "4.0.1",
                     "format": ["json"], "software": {"name": "EloSaúde", "version": "2.0.0"},
                     "implementation": {"description": "Fachada de leitura em ambiente local de testes"},
                     "rest": [{"mode": "server", "resource": [
                         {"type": t, "interaction": [{"code": c} for c in codigos]} for t, codigos in interacoes.items()]}]})


@router.get("/Patient/{pid}", summary="Paciente")
def ler_patient(pid: int, con=BANCO, agora=Depends(relogio), _u=Depends(LEITORES)):
    p = con.execute("SELECT * FROM pacientes WHERE id = ?", (pid,)).fetchone()
    if p:
        auditar_leitura(con, agora, _u.ator, pid, "fhir")
    return resposta(patient(p)) if p else nao_encontrado("Patient", str(pid))


@router.get("/Practitioner/{pid}", summary="Profissional")
def ler_practitioner(pid: int, con=BANCO, _u=Depends(LEITORES)):
    pr = con.execute("SELECT * FROM profissionais WHERE id = ?", (pid,)).fetchone()
    return resposta(practitioner(pr)) if pr else nao_encontrado("Practitioner", str(pid))


@router.get("/Schedule/{sid}", summary="Agenda do profissional")
def ler_schedule(sid: int, con=BANCO, _u=Depends(LEITORES)):
    pr = con.execute("SELECT * FROM profissionais WHERE id = ?", (sid,)).fetchone()
    return resposta(schedule(pr)) if pr else nao_encontrado("Schedule", str(sid))


SQL_SLOT = """SELECT v.*, EXISTS (SELECT 1 FROM consultas c WHERE c.vaga_id = v.id
                                   AND c.status IN ('AGENDADA','CONFIRMADA')) AS ocupada,
                     EXISTS (SELECT 1 FROM ofertas o WHERE o.vaga_id = v.id AND o.status = 'PENDENTE'
                              AND o.expira_em > ?) AS reservada
                FROM vagas v"""


@router.get("/Slot", summary="Vagas de um dia (busca por date)")
def buscar_slot(date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"), con=BANCO, agora=Depends(relogio),
                _u=Depends(LEITORES)):
    rows = con.execute(SQL_SLOT + " WHERE substr(v.inicio,1,10) = ? ORDER BY v.inicio",
                       (agora.isoformat(timespec="seconds"), date)).fetchall()
    return resposta(bundle([slot(v) for v in rows]))


@router.get("/Slot/{sid}", summary="Vaga")
def ler_slot(sid: int, con=BANCO, agora=Depends(relogio), _u=Depends(LEITORES)):
    v = con.execute(SQL_SLOT + " WHERE v.id = ?", (agora.isoformat(timespec="seconds"), sid)).fetchone()
    return resposta(slot(v)) if v else nao_encontrado("Slot", str(sid))


@router.get("/Appointment/{aid}", summary="Consulta")
def ler_appointment(aid: str, con=BANCO, _u=Depends(LEITORES)):
    if aid.startswith("espera-") and aid[7:].isdigit():
        le = con.execute("SELECT le.*, p.nome AS paciente FROM lista_espera le JOIN pacientes p ON p.id = le.paciente_id "
                         "WHERE le.id = ?", (int(aid[7:]),)).fetchone()
        return resposta(appointment_espera(le)) if le else nao_encontrado("Appointment", aid)
    if not aid.isdigit():
        return nao_encontrado("Appointment", aid)
    c = con.execute(SQL_CONSULTA + " WHERE c.id = ?", (int(aid),)).fetchone()
    return resposta(appointment(c)) if c else nao_encontrado("Appointment", aid)


@router.get("/Appointment", summary="Consultas de um dia (date) ou lista de espera (status=waitlist)")
def buscar_appointment(date: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"), status: str | None = None,
                       con=BANCO, _u=Depends(LEITORES)):
    if status == "waitlist":
        rows = con.execute("SELECT le.*, p.nome AS paciente FROM lista_espera le JOIN pacientes p ON p.id = le.paciente_id "
                           "WHERE le.status IN ('AGUARDANDO','OFERTADO') ORDER BY le.prioridade, le.entrou_em").fetchall()
        return resposta(bundle([appointment_espera(le) for le in rows]))
    if not date:
        return resposta({"resourceType": "OperationOutcome", "issue": [
            {"severity": "error", "code": "required", "diagnostics": "Informe date=AAAA-MM-DD ou status=waitlist"}]}, 400)
    rows = con.execute(SQL_CONSULTA + " WHERE substr(v.inicio,1,10) = ? ORDER BY v.inicio", (date,)).fetchall()
    itens = [appointment(c) for c in rows]
    if status:
        itens = [a for a in itens if a["status"] == status]
    return resposta(bundle(itens))
