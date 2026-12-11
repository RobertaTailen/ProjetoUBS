"""Honestidade das métricas e suporte a corpus externo, sem modelo real."""
import json

import pytest

from app.ia.excecoes import FalhaProvedor
from app.ia.providers.base import Disponibilidade
from app.ia.providers.ferramentas import SimuladoFerramentas
from ml import avaliar_ferramentas as avaliador


def test_simulacao_nao_tem_metrica_de_inteligencia_real():
    r = avaliador.executar()
    assert r["simulado"]["conformes"] == 24
    assert r["simulado"]["tool_selection_accuracy"] is None
    assert r["modelo_real"]["amostra"] == 0 and r["modelo_real"]["tool_selection_accuracy"] is None
    assert r["simulado"]["taxa_alucinacao"] is None


def test_modelo_descarregado_nao_gera(monkeypatch):
    class Descarregado:
        def __init__(self, config): pass
        def disponibilidade(self): return Disponibilidade(False,"modelo-nao-carregado")
        def planejar_ferramentas(self,*a): pytest.fail("Não deve gerar")
    monkeypatch.setattr(avaliador,"LMStudioFerramentas",Descarregado)
    r = avaliador.executar(modelo_real=True)
    assert r["modelo_real"]["motivo"] == "modelo-nao-carregado" and r["modelo_real"]["amostra"] == 0


def test_disponibilidade_sem_geracao_valida_nao_valida_integracao(monkeypatch):
    class Quebrado(SimuladoFerramentas):
        def __init__(self, config): super().__init__(falha=FalhaProvedor("resposta-invalida"))
        def disponibilidade(self): return Disponibilidade(True,"pronto")
    monkeypatch.setattr(avaliador,"LMStudioFerramentas",Quebrado)
    r = avaliador.executar(modelo_real=True)["modelo_real"]
    assert r["situacao"] == "pendente-sem-geracao-valida"
    assert r["tool_selection_accuracy"] is None and r["latencia_media_ms"] is None
    assert r["latencia_tentativas_ms"]["amostra"] == 24


def test_geracao_sem_ferramenta_nao_declara_tool_calling_validado(monkeypatch):
    class SemSelecao(SimuladoFerramentas):
        def __init__(self, config): super().__init__({"chamadas":[],"motivo":"esclarecer"})
        def disponibilidade(self): return Disponibilidade(True,"pronto")
    monkeypatch.setattr(avaliador,"LMStudioFerramentas",SemSelecao)
    assert avaliador.executar(modelo_real=True)["modelo_real"]["situacao"] == "sem-selecao-real-validada"


@pytest.mark.parametrize("alteracao", ["repetido","perfil","ferramenta","resultado","campo-extra","vazio"])
def test_corpus_externo_validado_antes_da_medicao(tmp_path, alteracao):
    d = json.loads((avaliador.RAIZ/"avaliacao_ferramentas.json").read_text(encoding="utf-8"))
    if alteracao == "repetido": d["casos"].append(d["casos"][0])
    if alteracao == "perfil": d["casos"][0]["perfil"] = "administrador"
    if alteracao == "ferramenta": d["casos"][0]["ferramenta"] = "sql"
    if alteracao == "resultado": d["casos"][0]["resultado"] = "qualquer"
    if alteracao == "campo-extra": d["casos"][0]["prompt"] = "ajuste"
    if alteracao == "vazio": d["casos"] = []
    p = tmp_path/"corpus.json"
    p.write_text(json.dumps(d),encoding="utf-8")
    with pytest.raises(ValueError): avaliador.carregar_corpus(p)


def test_corpus_externo_mantido_e_identificado_sem_alegar_independencia(tmp_path):
    d = {"casos":[{"id":"externo1","texto":"Quais consultas tenho?","perfil":"paciente",
                   "ferramenta":"consultar_meus_agendamentos","resultado":"sucesso"}]}
    p = tmp_path/"externo.json"
    p.write_text(json.dumps(d),encoding="utf-8")
    antes = p.read_bytes()
    r = avaliador.executar(p)
    assert p.read_bytes() == antes and "independência" in r["natureza"]
    assert r["corpus_sha256"] and r["simulado"]["amostra"] == 1
