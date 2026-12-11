"""AU-10: oferta vencida não pode prender a vaga quando o job periódico não roda."""
from datetime import timedelta

from tests.test_api import _cenario_lista, cli, rel  # noqa: F401


def preparar(cli):
    vagas, c, a, b, d = _cenario_lista(cli)
    oferta = cli.post(f"/api/v1/consultas/{c['id']}/cancelamento").json()["oferta_lista_espera"]
    return oferta


def ids_livres(cli):
    return [v["id"] for v in cli.get("/api/v1/vagas?data=2027-01-14").json()]


def test_au10_vencida_passa_ao_proximo_sem_o_job(cli, rel):
    oferta = preparar(cli)
    rel.agora += timedelta(hours=3)
    assert oferta["vaga_id"] not in ids_livres(cli)          # agora reservada para o próximo (RF-031)
    nova = cli.get(f"/api/v1/ofertas/{oferta['id'] + 1}").json()
    assert nova["status"] == "PENDENTE" and nova["vaga_id"] == oferta["vaga_id"]
    assert cli.get(f"/api/v1/ofertas/{oferta['id']}").json()["status"] == "EXPIRADA"


def test_au10_sem_mais_candidatos_a_vaga_volta_a_ficar_livre(cli, rel):
    oferta = preparar(cli)
    for _ in range(5):
        rel.agora += timedelta(hours=3)
        ids_livres(cli)
    assert oferta["vaga_id"] in ids_livres(cli)
    r = cli.post("/api/v1/consultas", json={"vaga_id": oferta["vaga_id"], "paciente_id": 1})
    assert r.status_code == 201, r.text
    assert cli.post("/api/v1/jobs/lembretes").status_code == 200
    assert not [x for x in cli.get("/api/v1/lista-espera").json() if x["status"] == "OFERTADO"]


def test_au10_vaga_ocupada_nunca_e_ofertada(cli, rel):
    oferta = preparar(cli)
    rel.agora += timedelta(hours=1)
    assert cli.post(f"/api/v1/ofertas/{oferta['id']}/aceite").status_code == 201
    rel.agora += timedelta(hours=5)
    ids_livres(cli)
    assert not [x for x in cli.get("/api/v1/lista-espera").json() if x["status"] == "OFERTADO"]


def test_indicadores_separam_oferta_feita_aceita_e_aproveitada(cli, rel):
    periodo = "/api/v1/indicadores?inicio=2027-01-01&fim=2027-01-31"
    oferta = preparar(cli)
    k = cli.get(periodo).json()
    assert (k["ofertas_feitas"], k["ofertas_aceitas"], k["vagas_reaproveitadas_com_presenca"]) == (1, 0, 0)
    rel.agora += timedelta(hours=1)
    assert cli.post(f"/api/v1/ofertas/{oferta['id']}/aceite").status_code == 201
    k = cli.get(periodo).json()
    assert (k["ofertas_feitas"], k["ofertas_aceitas"], k["vagas_reaproveitadas_com_presenca"]) == (1, 1, 0)
