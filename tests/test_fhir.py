"""Regressão da fachada FHIR: o que é declarado existe e as referências podem ser lidas.

A validação estrutural usa os modelos R4B da biblioteca fhir.resources; isto NÃO equivale
a conformidade com FHIR R4 (4.0.1), que exigiria o validador oficial da HL7.
"""
from fhir.resources.R4B.slot import Slot

from app.main import app
from tests.test_api import _cenario_lista, cli, rel  # noqa: F401


def test_capability_statement_corresponde_as_rotas(cli):
    declarado = {r["type"]: {i["code"] for i in r["interaction"]}
                 for r in cli.get("/fhir/metadata").json()["rest"][0]["resource"]}
    caminhos = app.openapi()["paths"]
    real = {t: ({"read"} if any(p.startswith(f"/fhir/{t}/{{") for p in caminhos) else set())
               | ({"search-type"} if f"/fhir/{t}" in caminhos else set()) for t in declarado}
    assert declarado == real


def test_referencias_dos_agendamentos_podem_ser_lidas(cli):
    vagas, c, *_ = _cenario_lista(cli)
    recurso = cli.get(f"/fhir/Appointment/{c['id']}").json()
    referencias = [s["reference"] for s in recurso["slot"]] + [p["actor"]["reference"] for p in recurso["participant"]]
    for ref in referencias:
        r = cli.get(f"/fhir/{ref}")
        assert r.status_code == 200 and r.json()["resourceType"] == ref.split("/")[0], ref
    vaga = Slot.model_validate(cli.get(f"/fhir/{referencias[0]}").json())
    assert vaga.status == "busy"
    assert cli.get(f"/fhir/{cli.get('/fhir/' + referencias[0]).json()['schedule']['reference']}").status_code == 200
    assert cli.get("/fhir/Slot/999999").json()["resourceType"] == "OperationOutcome"


def test_fachada_e_somente_leitura():
    metodos = {m for p, ops in app.openapi()["paths"].items() if p.startswith("/fhir") for m in ops}
    assert metodos == {"get"}


def test_espera_ja_atendida_nao_aparece_como_lista_de_espera(cli):
    _, c, *_ = _cenario_lista(cli)
    oferta = cli.post(f"/api/v1/consultas/{c['id']}/cancelamento").json()["oferta_lista_espera"]
    recurso = f"/fhir/Appointment/espera-{oferta['lista_espera_id']}"
    assert cli.get(recurso).json()["status"] == "waitlist"
    assert cli.post(f"/api/v1/ofertas/{oferta['id']}/aceite").status_code == 201
    r = cli.get(recurso)
    assert r.status_code == 404 and r.json()["resourceType"] == "OperationOutcome"
