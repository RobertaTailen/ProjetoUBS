"""Rotas FHIR (somente leitura). A tradução está em app.integracoes.fhir."""
from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from ..auth import exige
from ..comum import BANCO, auditar_leitura, iso, relogio
from ..integracoes import fhir as F

router = APIRouter(prefix="/fhir", tags=["FHIR R4"])
FHIR_JSON = "application/fhir+json"
LEITORES = exige("gerente", "recepcao", "integracao")


def resposta(recurso: dict, status: int = 200) -> JSONResponse:
    return JSONResponse(recurso, status_code=status, media_type=FHIR_JSON)


def nao_encontrado(tipo: str, id_: str) -> JSONResponse:
    return resposta(F.operacao_com_erro("not-found", f"{tipo}/{id_} não encontrado"), 404)


@router.get("/metadata", summary="CapabilityStatement: o que esta fachada FHIR oferece")
def metadata(agora=Depends(relogio)):
    return resposta(F.capacidades(iso(agora)))


@router.get("/Patient/{pid}", summary="Paciente")
def ler_patient(pid: int, con=BANCO, agora=Depends(relogio), _u=Depends(LEITORES)):
    p = F.linha(con, "pacientes", pid)
    if p:
        auditar_leitura(con, agora, _u.ator, pid, "fhir")
    return resposta(F.patient(p)) if p else nao_encontrado("Patient", str(pid))


@router.get("/Practitioner/{pid}", summary="Profissional")
def ler_practitioner(pid: int, con=BANCO, _u=Depends(LEITORES)):
    pr = F.linha(con, "profissionais", pid)
    return resposta(F.practitioner(pr)) if pr else nao_encontrado("Practitioner", str(pid))


@router.get("/Schedule/{sid}", summary="Agenda do profissional")
def ler_schedule(sid: int, con=BANCO, _u=Depends(LEITORES)):
    pr = F.linha(con, "profissionais", sid)
    return resposta(F.schedule(pr)) if pr else nao_encontrado("Schedule", str(sid))


@router.get("/Slot", summary="Vagas de um dia (busca por date)")
def buscar_slot(date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"), con=BANCO, agora=Depends(relogio),
                _u=Depends(LEITORES)):
    return resposta(F.bundle([F.slot(v) for v in F.vagas_do_dia(con, date, iso(agora))]))


@router.get("/Slot/{sid}", summary="Vaga")
def ler_slot(sid: int, con=BANCO, agora=Depends(relogio), _u=Depends(LEITORES)):
    v = F.vaga(con, sid, iso(agora))
    return resposta(F.slot(v)) if v else nao_encontrado("Slot", str(sid))


@router.get("/Appointment/{aid}", summary="Consulta")
def ler_appointment(aid: str, con=BANCO, _u=Depends(LEITORES)):
    if aid.startswith("espera-") and aid[7:].isdigit():
        le = F.espera(con, int(aid[7:]))
        return resposta(F.appointment_espera(le)) if le else nao_encontrado("Appointment", aid)
    if not aid.isdigit():
        return nao_encontrado("Appointment", aid)
    c = F.consulta(con, int(aid))
    return resposta(F.appointment(c)) if c else nao_encontrado("Appointment", aid)


@router.get("/Appointment", summary="Consultas de um dia (date) ou lista de espera (status=waitlist)")
def buscar_appointment(date: str | None = Query(None, pattern=r"^\d{4}-\d{2}-\d{2}$"), status: str | None = None,
                       con=BANCO, _u=Depends(LEITORES)):
    if status == "waitlist":
        return resposta(F.bundle([F.appointment_espera(le) for le in F.espera_ativa(con)]))
    if not date:
        return resposta(F.operacao_com_erro("required", "Informe date=AAAA-MM-DD ou status=waitlist"), 400)
    itens = [F.appointment(c) for c in F.consultas_do_dia(con, date)]
    if status:
        itens = [a for a in itens if a["status"] == status]
    return resposta(F.bundle(itens))
