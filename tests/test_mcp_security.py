"""Falha fechada antes da abertura do banco e limites do transporte."""
import asyncio
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from app import db
from app.isolamento import caminho_isolado
from app.mcp_local.server import EntradaLimitada, MAX_FRAME
from scripts.mcp_demo_client import ambiente
from tests.test_mcp_server import base, adaptador  # noqa: F401


@pytest.mark.parametrize("nome",["AGENDAUBS_DB","AGENDAUBS_ISOLATED_ROOT"])
def test_falta_configuracao_nao_abre_banco_padrao(adaptador,monkeypatch,nome):
    padrao = Path("agendaubs.db")
    antes = padrao.read_bytes() if padrao.exists() else None
    monkeypatch.delenv(nome)
    with pytest.raises(ValueError): db.conectar()
    with pytest.raises(ValueError): db.caminho_banco()
    assert (padrao.read_bytes() if padrao.exists() else None) == antes


@pytest.mark.parametrize("caminho",["agendaubs.db",str(Path("agendaubs_v2.db").resolve()),
                                  "C:/Windows/synthetic.sqlite3",":memory:"])
def test_caminho_fora_do_isolamento_recusado(adaptador,monkeypatch,caminho):
    monkeypatch.setenv("AGENDAUBS_DB",caminho)
    with pytest.raises(ValueError): db.conectar()


def test_marcador_adulterado_e_banco_alternativo(adaptador,base):
    p = base["raiz"]/".elosaude-synthetic.json"
    antes = p.read_bytes()
    try:
        p.write_text('{"dados":"reais"}',encoding="utf-8")
        with pytest.raises(ValueError): caminho_isolado()
    finally: p.write_bytes(antes)
    with pytest.raises(ValueError): db.conectar(str(base["raiz"]/"outro.sqlite3"))


def test_link_fisico_nao_pode_apontar_para_banco(adaptador,base):
    link = base["raiz"]/"duplicado.sqlite3"
    os.link(base["banco"],link)
    try:
        with pytest.raises(ValueError): caminho_isolado()
    finally:
        link.unlink()  # somente o link sintético criado pelo teste; banco original intacto


@pytest.mark.parametrize("frame",[b"x"*(MAX_FRAME+1),b'{"id":1,"id":2}\n',b'[]\n',
    b'{"method":"tools/call","params":{"name":"x","perfil":"gerente"}}\n',b'\xff\n',
    b'{"method":"tools/call","params":{"name":3}}\n',
    b'{"method":"tools/call","params":{"name":"x","arguments":["nao-expor"]}}\n',
    b'{"id":NaN}\n'])
def test_frames_inseguros_encerram_transporte(frame):
    async def executar():
        with pytest.raises((ValueError,UnicodeError)):
            await EntradaLimitada(io.BytesIO(frame)).__anext__()
    asyncio.run(executar())


def test_limite_de_frames_e_fim_de_entrada():
    async def executar():
        e = EntradaLimitada(io.BytesIO(b'{}\n'*65))
        for _ in range(64): assert await e.__anext__() == '{}\n'
        with pytest.raises(ValueError): await e.__anext__()
        with pytest.raises(StopAsyncIteration): await EntradaLimitada(io.BytesIO()).__anext__()
    asyncio.run(executar())


def test_ambiente_do_subprocesso_nao_propaga_segredos_arbitrarios(base,monkeypatch):
    monkeypatch.setenv("API_EXTERNA_TOKEN","nao-propagar")
    monkeypatch.setenv("PYTHONPATH","caminho-nao-autorizado")
    e = ambiente(base,"paciente")
    assert "API_EXTERNA_TOKEN" not in e and "PYTHONPATH" not in e
    assert e["AGENDAUBS_WORKER"] == "0" and e["AGENDAUBS_MCP_TRANSPORT"] == "stdio"


def test_caminho_convencional_continua_legitimo(tmp_path,monkeypatch):
    caminho = tmp_path/"convencional-legitimo.db"
    env = {k:os.environ[k] for k in ("SYSTEMROOT","TEMP","PATH") if k in os.environ}
    r = subprocess.run([sys.executable,"-c",
        "import sys; from app import db; c=db.conectar(sys.argv[1]); assert c.execute('PRAGMA foreign_keys').fetchone()[0]==1; c.close()",str(caminho)],
        env=env,capture_output=True,timeout=10,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    assert r.returncode == 0
    assert caminho.is_file()


def test_perda_de_todas_variaveis_nao_remove_guarda_da_fixture(adaptador,monkeypatch):
    for nome in ("AGENDAUBS_DB","AGENDAUBS_ISOLATED_ROOT","AGENDAUBS_MCP_ENABLED"):
        monkeypatch.delenv(nome)
    with pytest.raises(ValueError,match="banco-isolado-obrigatorio"):
        db.conectar()
