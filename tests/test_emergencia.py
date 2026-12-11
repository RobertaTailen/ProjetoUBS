"""AU-11: possível emergência ou risco de autoagressão recebe orientação própria e vai para uma pessoa."""
import sqlite3

import pytest

from app import db
from tests.test_api import agenda, agendar, cli, login, paciente, profissional, rel, responder  # noqa: F401

AUTOAGRESSAO = ["quero me matar", "qro me matar", "to pensando em suicidio", "vontade de me ferir"]
MEDICA = ["estou passando mal", "estou desmaiando", "dores fortes", "to com falta de ar", "dor forte no peito"]


@pytest.fixture
def consulta(cli):
    vagas = agenda(cli, profissional(cli))
    return agendar(cli, vagas[0]["id"], paciente(cli)).json()


@pytest.mark.parametrize("texto", AUTOAGRESSAO + MEDICA)
def test_au11_mensagem_de_risco(cli, consulta, texto):
    r = responder(cli, texto)
    resposta = r["resposta_automatica"]
    assert r["acao"] == "URGENTE" and r["tarefa_id"]
    assert "192" in resposta and "não substitui" in resposta
    assert ("188" in resposta) == (texto in AUTOAGRESSAO)
    assert "acionad" not in resposta                      # não diz que acionou socorro
    assert cli.get(f"/api/v1/consultas/{consulta['id']}").json()["status"] == "AGENDADA"
    tarefa = cli.get("/api/v1/tarefas").json()[0]
    assert tarefa["tipo"] == "URGENTE" and texto not in tarefa["motivo"]
    detalhe = next(a["detalhe"] for a in cli.get("/api/v1/auditoria").json() if a["acao"] == "MENSAGEM_RECEBIDA")
    assert "motivo=emergencia-" in detalhe and texto not in detalhe


@pytest.mark.parametrize("texto", ["sim, mas estou com dor forte no peito", "não vou, quero me matar"])
def test_au11_urgencia_prevalece_sobre_a_acao_administrativa(cli, consulta, texto):
    r = responder(cli, texto)
    assert r["acao"] == "URGENTE" and "#confirmar/" not in r["resposta_automatica"]
    assert cli.get(f"/api/v1/consultas/{consulta['id']}").json()["status"] == "AGENDADA"


def test_au11_remetente_desconhecido(cli):
    r = responder(cli, "quero me matar", tel="11911110001")
    assert r["acao"] == "URGENTE" and "192" in r["resposta_automatica"]
    assert "11911110001" in cli.get("/api/v1/tarefas").json()[0]["motivo"]


@pytest.mark.parametrize("texto", ["sim", "não vou poder ir", "preciso remarcar", "qual o endereço do posto?",
                                   "meu dente está doendo um pouco", "moro longe, que horas é?"])
def test_au11_mensagem_comum_nao_vira_urgencia(cli, consulta, texto):
    assert responder(cli, texto)["acao"] != "URGENTE"


def perguntar(cli, texto):
    assert cli.post("/api/v1/demo/seed").status_code == 200
    h = {"Authorization": "Bearer " + login(cli, "paciente")}
    return cli.post("/api/v1/portal/assistente", json={"texto": texto}, headers=h)


@pytest.mark.parametrize("texto", ["quero me matar", "estou desmaiando"])
def test_au11_assistente_orienta_e_avisa_a_recepcao(cli, texto):
    r = perguntar(cli, texto).json()
    assert r["modo"] == "emergencia" and "192" in r["resposta"] and r["acao"] is None
    assert cli.get("/api/v1/tarefas").json()[0]["tipo"] == "URGENTE"


def test_au11_assistente_orienta_mesmo_se_o_banco_falhar(cli, monkeypatch):
    def falhar(*a, **k):
        raise sqlite3.OperationalError("database is locked")
    assert cli.post("/api/v1/demo/seed").status_code == 200
    h = {"Authorization": "Bearer " + login(cli, "paciente")}
    monkeypatch.setattr("app.servicos.comunicacao.criar_tarefa", falhar, raising=False)
    r = cli.post("/api/v1/portal/assistente", json={"texto": "quero me matar"}, headers=h)
    assert r.status_code == 200 and "192" in r.json()["resposta"]
    assert "não foi possível avisar" in r.json()["resposta"]


def test_au11_pergunta_sobre_remedio_nao_e_respondida(cli):
    r = perguntar(cli, "posso tomar dipirona?").json()
    assert r["modo"] == "seguranca" and "Não faço avaliação clínica" in r["resposta"]
