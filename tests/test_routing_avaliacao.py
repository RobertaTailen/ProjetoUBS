"""Metodologia: denominadores, limites de hardware e separação entre rótulo e inferência."""
import json
from pathlib import Path

import pytest

from app.ia.excecoes import FalhaProvedor
from app.ia.providers.base import Disponibilidade
from app.ia.providers.ferramentas import LMStudioFerramentas
from app.ia.config import ConfigIA
from ml import avaliar_roteamento as avaliacao


def caso(**kwargs):
    return {"id": "E1", "texto": "Minhas consultas", "perfil": "paciente",
            "ferramenta": "consultar_meus_agendamentos", "resultado": "sucesso", **kwargs}


def salvar(tmp_path, casos):
    arquivo = tmp_path/"corpus.json"
    arquivo.write_text(json.dumps({"casos": casos}), encoding="utf-8")
    return arquivo


def test_corpus_externo_hash_preservado_e_rotulo_nao_altera_router(tmp_path):
    arquivo = salvar(tmp_path, [caso()])
    casos, digest = avaliacao.carregar(arquivo)
    antes = arquivo.read_bytes()
    a = avaliacao.avaliar(casos, "deterministica")
    casos[0].ferramenta = "consultar_vagas"
    b = avaliacao.avaliar(casos, "deterministica")
    assert a["detalhes"][0]["selecionada"] == b["detalhes"][0]["selecionada"] == "consultar_meus_agendamentos"
    assert a["selecao_administrativos"] == 1 and b["selecao_administrativos"] == 0
    assert arquivo.read_bytes() == antes and len(digest) == 64


@pytest.mark.parametrize("casos", [[], [caso(), caso()], [caso(perfil="admin")],
    [caso(ferramenta="sql")], [caso(resultado="inventado")], [caso(extra="ignorar")],
    [caso(ferramenta=None, argumentos={})], [caso(argumentos={"paciente_id": 1})]])
def test_corpus_rejeita_entradas_invalidas(tmp_path, casos):
    with pytest.raises(ValueError):
        avaliacao.carregar(salvar(tmp_path, casos))


def test_argumentos_validados_e_recusa_nao_vira_conclusao_correta(tmp_path):
    casos, _ = avaliacao.carregar(salvar(tmp_path, [caso(argumentos={"limite": 10, "situacao": "futuras"})]))
    r = avaliacao.avaliar(casos, "deterministica")
    assert r["parametros_corretos"] == 1 and r["conclusao_correta"] == 1
    assert r["respondidos"] == 1 and r["latencia_com_modelo"]["n"] == 0
    class Recusar:
        def selecionar(self, *args): return "esclarecer", {}
    r = avaliacao.avaliar(casos, "llm", Recusar(), verificar_recursos=False)
    assert r["conclusao_correta"] == 0 and r["respondidos"] == 0
    assert r["fundamentacao_estrutural_respondidos"] is None


@pytest.mark.parametrize("foto,esperado", [(None, False),
    ({"uso_pct":94,"disponivel_mib":501}, False), ({"uso_pct":95,"disponivel_mib":700}, True),
    ({"uso_pct":90,"disponivel_mib":499}, True)])
def test_limites_memoria(foto, esperado):
    assert avaliacao.pressao(foto) is esperado


def test_pressao_interrompe_antes_de_qualquer_geracao(tmp_path, monkeypatch):
    casos, _ = avaliacao.carregar(salvar(tmp_path, [caso()]))
    monkeypatch.setattr(avaliacao, "memoria", lambda: {"uso_pct": 97, "disponivel_mib": 100})
    r = avaliacao.avaliar(casos, "llm", object())
    assert r["amostra"] == 0 and r["interrupcao"]["motivo"] == "pressao-de-memoria"
    assert r["latencia_todos"]["media_ms"] is None and r["selecao_todos"] is None


def test_timeout_interrompe_sequencia(tmp_path):
    casos, _ = avaliacao.carregar(salvar(tmp_path, [caso(), caso(id="E2")]))
    class Lento:
        def selecionar(self, *args): raise FalhaProvedor("timeout")
    r = avaliacao.avaliar(casos, "llm", Lento(), verificar_recursos=False)
    assert r["amostra"] == 1 and r["timeout"] == 1 and r["interrupcao"]


class ProvedorTeste:
    def __init__(self, config):
        self.modelo, self.geracoes = config.modelo, []

    def disponibilidade(self):
        return Disponibilidade(True, "disponivel", (self.modelo,))

    def selecionar(self, texto, candidatas, prazo):
        return "esclarecer", {}


@pytest.mark.parametrize("somente_a", [True, False])
def test_roteiro_real_exige_opt_in_e_colunas_separadas(tmp_path, monkeypatch, somente_a):
    arquivo = salvar(tmp_path, [caso()])
    monkeypatch.setattr(avaliacao, "SeletorObservado", ProvedorTeste)
    monkeypatch.setattr(avaliacao, "memoria", lambda: None)
    r = avaliacao.executar(arquivo, modelo_real=True, somente_a=somente_a)
    assert r["A"]["chamadas_modelo"] == 1 and r["B"]["chamadas_modelo"] == 0
    assert r["config"]["max_tokens"] == 128 and r["config"]["temperatura"] == 0


def test_modelo_ausente_ou_multiplos_nao_geram(tmp_path, monkeypatch):
    arquivo = salvar(tmp_path, [caso()])
    class Ausente(ProvedorTeste):
        def disponibilidade(self): return Disponibilidade(False, "indisponivel")
    monkeypatch.setattr(avaliacao, "SeletorObservado", Ausente)
    assert avaliacao.executar(arquivo, True)["A"]["situacao"] == "bloqueada"
    class Multiplos(ProvedorTeste):
        def disponibilidade(self): return Disponibilidade(True, "disponivel", (self.modelo, "outro"))
    monkeypatch.setattr(avaliacao, "SeletorObservado", Multiplos)
    assert avaliacao.executar(arquivo, True)["A"]["situacao"] == "bloqueada"


def test_provedor_observado_apenas_no_harness(monkeypatch):
    p = avaliacao.SeletorObservado(ConfigIA())
    monkeypatch.setattr(LMStudioFerramentas, "_solicitar", lambda *a, **k: ({"message": {"content": "{}"}}, (4, 5)))
    p._solicitar([{"role": "user", "content": "sintético"}], 100, response_format={})
    assert len(p.geracoes) == 1 and p.geracoes[0]["tokens"] == (4, 5)


@pytest.mark.parametrize("coluna,arquivo", [("A", "avaliacao-real-a-revisao.json"), ("C", "avaliacao-real.json")])
def test_replay_bruto_real_preserva_resultados_apos_guarda_de_filtros(coluna, arquivo):
    # Replay é regressão de transporte, não nova medição de inteligência ou desempenho.
    pasta = Path(__file__).resolve().parents[1]/"docs/fase-04-otimizacao/evidencias"
    bruto = json.loads((pasta/arquivo).read_text(encoding="utf-8"))
    geracoes = iter(bruto["geracoes_reais"][:2] if coluna == "C" else bruto["geracoes_reais"])
    class Replay(avaliacao.SeletorLocal):
        def _solicitar(self, *args, **kwargs):
            r = next(geracoes)
            return r["escolha"], r["tokens"]
    casos, _ = avaliacao.carregar(avaliacao.RAIZ/"avaliacao_roteamento.json")
    atual = avaliacao.avaliar(casos, "llm" if coluna == "A" else "hibrida", Replay(ConfigIA()), verificar_recursos=False)
    assert [(d["id"], d["codigo"], d["selecionada"], d["ferramentas"]) for d in atual["detalhes"]] == [
        (d["id"], d["codigo"], d["selecionada"], d["ferramentas"]) for d in bruto[coluna]["detalhes"]]
    assert list(geracoes) == []
