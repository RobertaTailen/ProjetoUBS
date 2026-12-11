"""AU-03: nenhuma solicitação recebida pode sumir dentro de outra."""
from concurrent.futures import ThreadPoolExecutor

from tests.test_api import agenda, agendar, cli, paciente, profissional, rel, responder  # noqa: F401

ROTA = "/api/v1/mensagens/recebidas"


def tarefas(cli):
    return cli.get("/api/v1/tarefas").json()


def test_au03_remetentes_desconhecidos_diferentes_geram_tarefas_diferentes(cli):
    a = responder(cli, "preciso de uma consulta", tel="11911110001")
    b = responder(cli, "preciso de uma consulta", tel="11911110002")
    assert a["tarefa_id"] != b["tarefa_id"]
    motivos = " ".join(t["motivo"] for t in tarefas(cli))
    assert "11911110001" in motivos and "11911110002" in motivos


def test_au03_pedidos_distintos_do_mesmo_numero_sao_preservados(cli):
    a = responder(cli, "quero marcar dentista", tel="11911110001")
    b = responder(cli, "e também o médico para minha filha", tel="11911110001")
    c = responder(cli, "quero marcar dentista", tel="11911110001")   # repetição idêntica
    assert a["tarefa_id"] != b["tarefa_id"] and c["tarefa_id"] == a["tarefa_id"]
    assert len(tarefas(cli)) == 2


def test_au03_remetentes_simultaneos(cli):
    with ThreadPoolExecutor(10) as pool:
        ids = list(pool.map(lambda n: responder(cli, "oi", tel=f"119111100{n:02d}")["tarefa_id"], range(10)))
    assert len(set(ids)) == 10 and len(tarefas(cli)) == 10


def test_au03_reenvio_com_a_mesma_chave_nao_repete_o_efeito(cli):
    vagas = agenda(cli, profissional(cli))
    c = agendar(cli, vagas[0]["id"], paciente(cli)).json()
    corpo = {"telefone": "11999990001", "texto": "vou comparecer"}
    chave = {"Idempotency-Key": "msg-sintetica-1"}
    a, b = (cli.post(ROTA, json=corpo, headers=chave) for _ in range(2))
    assert a.status_code == b.status_code == 200 and a.json() == b.json()
    recebidas = [x for x in cli.get("/api/v1/auditoria").json() if x["acao"] == "MENSAGEM_RECEBIDA"]
    assert len(recebidas) == 1
    assert cli.get(f"/api/v1/consultas/{c['id']}").json()["status"] == "CONFIRMADA"
    outro = cli.post(ROTA, json={**corpo, "texto": "não vou"}, headers=chave)
    assert outro.status_code == 409


def test_au03_sem_chave_cada_mensagem_e_registrada(cli):
    for _ in range(2):
        responder(cli, "oi", tel="11911110001")
    assert sum(x["acao"] == "MENSAGEM_RECEBIDA" for x in cli.get("/api/v1/auditoria").json()) == 2
