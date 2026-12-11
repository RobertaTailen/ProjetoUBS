"""O transporte compartilha uma única geração entre instâncias e libera após falha."""
import threading

import pytest

from app.ia.config import ConfigIA
from app.ia.excecoes import FalhaProvedor
from app.ia.providers import lmstudio
from app.ia.providers.ferramentas import LMStudioFerramentas


def test_geracao_unica_compartilhada_entre_interpretacao_e_ferramentas(monkeypatch):
    sem = threading.BoundedSemaphore(1)
    monkeypatch.setattr(lmstudio, "_GERACOES", sem)
    p = lmstudio.LMStudio(ConfigIA())
    outra = LMStudioFerramentas(ConfigIA())
    def durante(*args):
        with pytest.raises(FalhaProvedor, match="limite-concorrencia"):
            outra._json("http://127.0.0.1:1234/v1/chat/completions", {})
        return {"ok": True}
    monkeypatch.setattr(p, "_json_direto", durante)
    assert p._json("http://127.0.0.1:1234/v1/chat/completions", {}) == {"ok": True}
    assert sem.acquire(blocking=False)
    sem.release()


def test_falha_libera_geracao_e_get_nao_ocupa_vaga(monkeypatch):
    sem = threading.BoundedSemaphore(1)
    monkeypatch.setattr(lmstudio, "_GERACOES", sem)
    p = lmstudio.LMStudio(ConfigIA())
    def falhar(*args):
        raise FalhaProvedor("timeout")
    monkeypatch.setattr(p, "_json_direto", falhar)
    with pytest.raises(FalhaProvedor, match="timeout"):
        p._json("http://127.0.0.1:1234/v1/chat/completions", {})
    assert sem.acquire(blocking=False)
    monkeypatch.setattr(p, "_json_direto", lambda *a: {"estado": "pronto"})
    assert p._json("http://127.0.0.1:1234/api/v0/models") == {"estado": "pronto"}
    sem.release()


@pytest.mark.parametrize("orcamento", [0, 61])
def test_avaliacao_real_recusa_orcamento_sem_limite(orcamento):
    from ml.avaliar_ferramentas import executar
    with pytest.raises(ValueError, match="Orçamento"):
        executar(modelo_real=True, orcamento=orcamento)
