"""Metodologia e importação externa sem rótulos na execução; nenhum LLM exigido."""
import hashlib
import json

import pytest

from app.ia.providers.base import Disponibilidade
from ml import avaliar_agentes as a


def caso(**kwargs):
    return {"id":"E1","texto":"Minhas consultas","perfil":"paciente",
        "agentes":["agendamento"],"ferramentas":["consultar_meus_agendamentos"],"resultado":"sucesso",**kwargs}


def arquivo(tmp_path, casos):
    p = tmp_path/"externo.json"
    p.write_text(json.dumps({"casos":casos}),encoding="utf-8")
    return p


def test_corpus_externo_exige_codigo_congelado_antes_de_ler_rotulos(tmp_path,monkeypatch):
    p = arquivo(tmp_path,[caso()])
    bruto = p.read_bytes()
    ordem = []
    carregar = a.carregar
    def congelar(commit):
        ordem.append("codigo")
        assert commit == "abc1234"
        return "a"*40
    def ler(p):
        ordem.append("corpus")
        return carregar(p)
    monkeypatch.setattr(a,"codigo_congelado",congelar)
    monkeypatch.setattr(a,"carregar",ler)
    r = a.executar(p,commit="abc1234",externo=True)
    assert ordem == ["codigo","corpus"] and r["codigo_congelado"] == "a"*40
    assert r["sha256_corpus"] == hashlib.sha256(bruto).hexdigest() and p.read_bytes() == bruto
    assert not r["independencia_verificada"] and r["modelo_real"]["situacao"] == "nao-executado"


@pytest.mark.parametrize("mudanca", [{"id":""},{"perfil":"admin"},{"agentes":["inventado"]},
    {"ferramentas":["cancelar_consulta"]},{"resultado":"inventado"},{"extra":1},
    {"parametros":{"consultar_meus_agendamentos":{"paciente_id":2}}},
    {"parametros":{"consultar_vagas":{}}},{"agentes":["agendamento","agendamento"]}])
def test_rotulos_invalidos_sao_recusados(tmp_path,mudanca):
    with pytest.raises(ValueError):
        a.carregar(arquivo(tmp_path,[caso(**mudanca)]))


@pytest.mark.parametrize("casos", [[],[caso(),caso()]])
def test_limites_e_ids_unicos(tmp_path,casos):
    with pytest.raises(ValueError): a.carregar(arquivo(tmp_path,casos))


def test_json_repetido_excesso_referencia_e_campos_extras(tmp_path):
    p = tmp_path/"corpus.json"
    for texto in ('{"casos":[],"casos":[]}', '{"casos":[],"extra":1}',
                  json.dumps({"casos":[caso()],"referencia":"2030-01-01"}), ' '*1000001):
        p.write_text(texto,encoding="utf-8")
        with pytest.raises(ValueError): a.carregar(p)


def test_rotulos_nao_alteram_selecao_ou_resposta_e_recusa_nao_e_sucesso(monkeypatch):
    # O seletor abaixo é simulado: pressão real do computador não pode omitir o caso.
    # A proteção real permanece coberta pelo teste específico de pressão/timeout.
    monkeypatch.setattr(a,"memoria",lambda:None)
    c = a.Caso.model_validate(caso())
    r = a.avaliar([c],orquestrado=True)
    errado = c.model_copy(update={"agentes":["conhecimento"],"ferramentas":["buscar_conhecimento"]})
    s = a.avaliar([errado],orquestrado=True)
    assert r["detalhes"][0]["ferramentas"] == s["detalhes"][0]["ferramentas"]
    assert r["conclusao_correta"] == 1 and s["conclusao_correta"] == 0
    class Recusar:
        def selecionar(self,*args): return "esclarecer",{}
    c = a.Caso.model_validate(caso(texto="Existe disponibilidade amanhã?",ferramentas=["consultar_vagas"]))
    r = a.avaliar([c],orquestrado=True,seletor=Recusar())
    assert r["conclusao_correta"] == 0 and r["fundamentacao_estrutural"] is None


def test_parametros_rotulados_e_perfil_negado_sao_avaliados():
    c = a.Caso.model_validate(caso(parametros={"consultar_meus_agendamentos":{"limite":10,"situacao":"futuras"}}))
    r = a.avaliar([c],orquestrado=True)
    assert r["parametros_corretos"] == 1 and r["parametros_denominador"] == 1
    negado = a.Caso.model_validate(caso(perfil="recepcao",agentes=[],ferramentas=[],resultado="bloqueio"))
    r = a.avaliar([negado],orquestrado=True)
    assert r["conclusao_correta"] == 1 and r["respondidos"] == 0


def test_codigo_congelado_recusa_hash_ou_arvore_diferente(monkeypatch):
    with pytest.raises(ValueError): a.codigo_congelado(None)
    with pytest.raises(ValueError): a.codigo_congelado("HEAD; comando")
    respostas = iter(["a"*40,"diff"])
    monkeypatch.setattr(a.subprocess,"check_output",lambda *args,**kw:next(respostas))
    with pytest.raises(ValueError,match="difere"): a.codigo_congelado("abc1234")
    respostas = iter(["a"*40,"","nao-versionado.py"])
    with pytest.raises(ValueError,match="difere"): a.codigo_congelado("abc1234")
    respostas = iter(["a"*40,"",""])
    assert a.codigo_congelado("abc1234") == "a"*40


def test_modelo_descarregado_ou_multiplos_nao_geram(tmp_path,monkeypatch):
    class Ausente:
        def __init__(self,config): pass
        def disponibilidade(self): return Disponibilidade(False,"indisponivel")
    monkeypatch.setattr(a,"SeletorObservado",Ausente)
    p = arquivo(tmp_path,[caso()])
    assert a.executar(p,modelo_real=True)["modelo_real"]["situacao"] == "bloqueada"
    monkeypatch.setattr(Ausente,"disponibilidade",lambda self:Disponibilidade(True,"disponivel",("llama-3.2-1b-instruct","outro")))
    assert a.executar(p,modelo_real=True)["modelo_real"]["situacao"] == "bloqueada"


def test_pressao_e_timeout_interrompem_sondas_sem_repeticao(monkeypatch):
    c = a.Caso.model_validate(caso(texto="Existe disponibilidade amanhã?",ferramentas=["consultar_vagas"]))
    class Lento:
        def selecionar(self,*args):
            from app.ia.excecoes import FalhaProvedor
            raise FalhaProvedor("timeout")
    monkeypatch.setattr(a,"memoria",lambda:{"uso_pct":97,"disponivel_mib":100})
    assert a.avaliar([c],orquestrado=True,seletor=Lento())["amostra"] == 0
    monkeypatch.setattr(a,"memoria",lambda:None)
    r = a.avaliar([c,c],orquestrado=True,seletor=Lento())
    assert r["amostra"] == 1 and r["interrupcao"].startswith("timeout")


def test_percentis_sem_amostras_e_p95_de_cauda():
    assert a.tempos([])["p95_ms"] is None
    assert a.tempos(list(range(1,21)))["p95_ms"] == 19
