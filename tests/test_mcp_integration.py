"""SDK oficial em subprocessos reais, identidade isolada e independência dos portais."""
import asyncio
import importlib.util
import json
import os
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from app import db
from scripts import mcp_demo_client as demo
from tests.test_mcp_server import base  # noqa: F401

SDK = pytest.mark.skipif(importlib.util.find_spec("mcp") is None,reason="SDK MCP opcional ausente")


@pytest.fixture(autouse=True)
def cobertura_subprocessos(monkeypatch):
    # Medir o processo de protocolo efetivo; nenhum módulo de transporte é excluído.
    import coverage
    atual = coverage.Coverage.current()
    if atual is None:
        return
    original = demo.parametros_servidor
    def parametros(*args):
        p = original(*args)
        p.args = ["-X","utf8","-m","coverage","run","--parallel-mode","--source=app","-m","app.mcp_local.server"]
        p.env["COVERAGE_FILE"] = str(Path(atual.config.data_file).resolve())
        return p
    monkeypatch.setattr(demo,"parametros_servidor",parametros)


@SDK
def test_sete_leituras_descoberta_erros_e_encerramento_real(base):
    resultado = asyncio.run(demo.demonstrar(base))
    assert resultado["resumo"]["equivalencias"] == 7
    assert resultado["resumo"]["conexoes"] == resultado["resumo"]["encerramentos"] == 4
    assert resultado["persistencia_administrativa_inalterada"]


@SDK
def test_isolamento_de_duas_sessoes_e_parametro_profissional(base):
    from mcp import Client
    async def executar():
        resultados = []
        for login in ("paciente","paciente2"):
            async with Client(demo.parametros_servidor(base,login),cache=None,read_timeout_seconds=7) as c:
                await c.list_tools()
                r = await c.call_tool("consultar_meus_agendamentos",{})
                assert not r.is_error
                resultados.append(r.structured_content)
                r = await c.call_tool("consultar_meus_agendamentos",{"paciente_id":999})
                assert r.is_error
                if login == "paciente":
                    with closing(db.conectar()) as con,con:
                        con.execute("UPDATE usuarios SET perfil='gerente' WHERE login='paciente'")
                    try:
                        r = await c.call_tool("consultar_indicadores",{"inicio":"2027-01-11","fim":"2027-01-11"})
                        assert r.is_error and json.loads(r.content[0].text)["codigo"] == "token-invalido"
                    finally:
                        with closing(db.conectar()) as con,con:
                            con.execute("UPDATE usuarios SET perfil='paciente' WHERE login='paciente'")
        assert resultados[0] != resultados[1]
        async with Client(demo.parametros_servidor(base,"profissional"),cache=None,read_timeout_seconds=7) as c:
            await c.list_tools()
            r = await c.call_tool("consultar_agenda_profissional",{"dia":"2027-01-11","profissional_id":1})
            assert r.is_error
    asyncio.run(executar())


@SDK
def test_repeticao_real_e_erro_sanitizado(base):
    from mcp import Client
    async def executar():
        async with Client(demo.parametros_servidor(base,"paciente"),cache=None,read_timeout_seconds=7) as c:
            await c.list_tools()
            a = await c.call_tool("consultar_lista_espera",{})
            b = await c.call_tool("consultar_lista_espera",{})
            assert not a.is_error and b.is_error
            assert json.loads(b.content[0].text)["codigo"] == "chamada-repetida"
            r = await c.call_tool("buscar_conhecimento",{"pergunta":"SELECT * FROM pacientes"})
            assert r.is_error and "SELECT" not in r.content[0].text
    asyncio.run(executar())


@SDK
def test_handshake_initialize_compativel_no_modo_legacy(base):
    from mcp import Client
    async def executar():
        async with Client(demo.parametros_servidor(base,"paciente"),mode="legacy",cache=None,
                          read_timeout_seconds=7) as c:
            assert c.protocol_version == "2025-11-25"
            lista = await c.list_tools()
            assert any(t.name == "consultar_meus_agendamentos" for t in lista.tools)
            r = await c.call_tool("consultar_meus_agendamentos",{})
            assert not r.is_error and r.structured_content is not None
    asyncio.run(executar())


@SDK
def test_entrada_excessiva_e_desconexao_nao_deixam_orfao(base):
    import psutil
    env = {k:os.environ[k] for k in ("SYSTEMROOT","TEMP","PATH") if k in os.environ}
    parametros = demo.parametros_servidor(base,"paciente")
    env.update(parametros.env)
    for entrada in (b"x"*16385,b""):
        p = subprocess.Popen([sys.executable,*parametros.args],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            stdout,stderr = p.communicate(entrada,timeout=15)
            assert p.returncode is not None and not psutil.pid_exists(p.pid)
            assert not stdout and base["tokens"]["paciente"].encode() not in stderr
        finally:
            if p.poll() is None:
                p.kill()
                p.wait(timeout=5)


@SDK
def test_falha_de_auditoria_via_protocolo_descarta_resultado(base):
    from mcp import Client
    antes = demo.foto()
    with closing(db.conectar()) as con,con:
        con.execute("CREATE TRIGGER falha_mcp_resposta BEFORE INSERT ON auditoria WHEN NEW.acao='MCP_LOCAL' AND json_extract(NEW.detalhe,'$.etapa')='chamada' BEGIN SELECT RAISE(ABORT,'segredo-sintetico'); END")
    async def executar():
        async with Client(demo.parametros_servidor(base,"paciente"),cache=None,read_timeout_seconds=7) as c:
            await c.list_tools()
            r = await c.call_tool("consultar_meus_agendamentos",{})
            assert r.is_error and r.structured_content is None
            assert "segredo-sintetico" not in r.content[0].text
    try:
        asyncio.run(executar())
    finally:
        with closing(db.conectar()) as con,con: con.execute("DROP TRIGGER falha_mcp_resposta")
    assert demo.foto() == antes


def test_mcp_ausente_nao_impede_backend_e_agentes(base,monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    monkeypatch.setitem(sys.modules,"mcp",None)
    monkeypatch.setenv("AGENDAUBS_AI_AGENTS_ENABLED","1")
    monkeypatch.setenv("AGENDAUBS_AI_ENABLED","0")
    with TestClient(app) as c:
        g = {"Authorization":"Bearer "+base["tokens"]["gerente"]}
        p = {"Authorization":"Bearer "+base["tokens"]["paciente"]}
        assert c.get("/api/v1/ia/ferramentas").status_code == 401
        assert c.get("/api/v1/ia/ferramentas",headers=p).status_code == 403
        painel = c.get("/api/v1/ia/ferramentas",headers=g).json()
        assert painel["mcp"]["metricas_compartilhadas"] is False
        assert c.get("/api/v1/portal/consultas",headers=p).status_code == 200
        r = c.post("/api/v1/assistente",headers=p,json={"texto":"Quais documentos devo levar?"})
        assert r.status_code == 200 and r.json()["fontes"]
        assert len(painel["agentes"]["registro"]) == 3


@SDK
def test_sessao_ociosa_tem_prazo_e_inicializacao_sem_credencial_falha(base):
    parametros = demo.parametros_servidor(base,"paciente")
    operacional = {k:os.environ[k] for k in ("SYSTEMROOT","TEMP","PATH") if k in os.environ}
    for cenario in ("ociosa","sem-credencial","expirada","perfil-adulterado","fora-demo"):
        env = {**operacional,**parametros.env,"AGENDAUBS_MCP_SESSION_SECONDS":"10"}
        if cenario == "sem-credencial": env.pop("AGENDAUBS_MCP_TOKEN")
        if cenario in ("expirada","perfil-adulterado"):
            import time
            from app import auth
            env["AGENDAUBS_MCP_TOKEN"] = auth.emitir_token("paciente",
                "gerente" if cenario == "perfil-adulterado" else "paciente",
                agora=time.time()-auth.VALIDADE_S-10 if cenario == "expirada" else None)[0]
        if cenario == "fora-demo": env["AGENDAUBS_DEMO"] = "0"
        p = subprocess.Popen([sys.executable,*parametros.args],stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        try:
            p.wait(timeout=20)  # stdin permanece aberto; expiração deve encerrar sozinha
            assert p.returncode == 1
            assert p.stdout.read() == b""
            erro = p.stderr.read()
            assert b"Traceback" not in erro and base["tokens"]["paciente"].encode() not in erro
        finally:
            if p.poll() is None: p.kill(); p.wait(timeout=5)
            p.stdin.close(); p.stdout.close(); p.stderr.close()


def test_resumo_gerencial_recusa_arquivo_inesperado(tmp_path,monkeypatch):
    from app.servicos import mcp_local as backend
    p = tmp_path/"relatorio.json"
    monkeypatch.setattr(backend,"RELATORIO",p)
    for dado in ('{"mensagem":"nao-expor"}',"x"*32001):
        p.write_text(dado,encoding="utf-8")
        assert backend.painel()["avaliacao"] is None


def test_sdk_opcional_ausente_e_auditoria_nao_propaga_detalhe(tmp_path,monkeypatch):
    from app.servicos import mcp_local as backend
    def ausente(nome): raise backend.importlib.metadata.PackageNotFoundError(nome)
    monkeypatch.setattr(backend.importlib.metadata,"version",ausente)
    monkeypatch.setattr(backend,"RELATORIO",tmp_path/"ausente.json")
    assert backend.painel()["sdk"] is None and backend.painel()["avaliacao"] is None


def test_dominio_e_agentes_nao_dependem_do_sdk():
    import ast
    raiz = Path(__file__).resolve().parents[1]/"app"
    for pasta in ("ia","servicos","rotas","integracoes"):
        for p in (raiz/pasta).rglob("*.py"):
            for no in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
                nomes = [a.name for a in no.names] if isinstance(no,ast.Import) else [no.module or ""] if isinstance(no,ast.ImportFrom) else []
                assert not any(n == "mcp" or n.startswith("mcp.") or n == "mcp_types" for n in nomes),p
