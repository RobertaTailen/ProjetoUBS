"""Demonstração independente: SDK oficial, subprocessos stdio e dados sintéticos isolados."""
import argparse
import asyncio
import hashlib
import json
import math
import os
import secrets
import statistics
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0,str(RAIZ))


class BaseSintetica(dict):
    def __repr__(self):
        return "<BaseSintetica temporaria; credenciais omitidas>"


@contextmanager
def base_sintetica():
    from app import auth, db, seed
    from app.comum import relogio
    from app.schemas import LoginIn
    from app.servicos.acesso import autenticar
    from app.isolamento import exigir_banco_isolado
    with tempfile.TemporaryDirectory(prefix="elosaude-mcp-") as pasta, exigir_banco_isolado():
        raiz = Path(pasta).resolve()
        banco = raiz/"synthetic.sqlite3"
        (raiz/".elosaude-synthetic.json").write_text(json.dumps(
            {"versao":1,"dados":"sinteticos","banco":"synthetic.sqlite3"}),encoding="utf-8")
        variaveis = {"AGENDAUBS_DB":str(banco),"AGENDAUBS_ISOLATED_ROOT":str(raiz),
            "AGENDAUBS_DEMO":"1","AGENDAUBS_SECRET":secrets.token_hex(32),"AGENDAUBS_MCP_ENABLED":"0",
            "AGENDAUBS_WORKER":"0","AGENDAUBS_AUTO_SEED":"0"}
        antes = {k:os.environ.get(k) for k in variaveis}
        os.environ.update(variaveis)
        try:
            db.inicializar()
            con = db.conectar()
            try:
                seed.popular(con,relogio())
                tokens = {}
                for login in ("paciente","paciente2","gerente","profissional"):
                    senha = secrets.token_urlsafe(32)
                    h,sal = auth.hash_senha(senha)
                    con.execute("UPDATE usuarios SET senha_hash=?,sal=? WHERE login=?", (h,sal,login))
                    con.commit()
                    tokens[login] = autenticar(con,LoginIn(login=login,senha=senha),relogio())["token"]
            finally:
                con.close()
            yield BaseSintetica(raiz=raiz,banco=banco,tokens=tokens,segredo=variaveis["AGENDAUBS_SECRET"])
        finally:
            for k,v in antes.items():
                if v is None:
                    os.environ.pop(k,None)
                else:
                    os.environ[k] = v


def ambiente(base, login):
    # Além desta lista, o SDK herda somente suas variáveis operacionais documentadas.
    return {"AGENDAUBS_DB":str(base["banco"]),"AGENDAUBS_ISOLATED_ROOT":str(base["raiz"]),
            "AGENDAUBS_DEMO":"1","AGENDAUBS_MCP_ENABLED":"1","AGENDAUBS_MCP_TRANSPORT":"stdio",
            "AGENDAUBS_MCP_TOKEN":base["tokens"][login],"AGENDAUBS_SECRET":base["segredo"],
            "AGENDAUBS_WORKER":"0","AGENDAUBS_AUTO_SEED":"0","PYTHONUTF8":"1"}


def parametros_servidor(base, login):
    from mcp.client.stdio import StdioServerParameters
    return StdioServerParameters(command=sys.executable,args=["-X","utf8","-m","app.mcp_local.server"],
        cwd=str(RAIZ),env=ambiente(base,login))


def foto():
    from app import db
    con = db.conectar()
    try:
        tabelas = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name != 'auditoria' ORDER BY name")]
        dados = {t:[tuple(r) for r in con.execute('SELECT * FROM "'+t+'" ORDER BY rowid')] for t in tabelas}
        return hashlib.sha256(json.dumps(dados,sort_keys=True).encode()).hexdigest()
    finally:
        con.close()


def direto(base,login,nome,args):
    from app.auth import ler_token,Usuario
    from app.comum import relogio
    from app.ia.tools.executor import Executor
    from app.ia.tools.permissions import Contexto
    from app.ia.tools.schemas import Chamada
    from app.servicos.ferramentas_ia import LeiturasControladas
    d = ler_token(base["tokens"][login])
    usuario = Usuario(d["sub"],d["perfil"])
    agora = relogio()
    inicio = time.perf_counter()
    resultado = Executor(Contexto(usuario.perfil,agora),LeiturasControladas(usuario,agora),
        lambda e:None,time.monotonic()+5).executar(Chamada(nome=nome,argumentos=args))["dados"]
    return resultado,(time.perf_counter()-inicio)*1000


async def demonstrar(base):
    import importlib.metadata
    import psutil
    from mcp import Client
    from app.comum import relogio
    from app.ia.tools.registry import REGISTRO
    from app.schemas_mcp import ResumoAvaliacao
    from datetime import timedelta

    dia = (relogio()+timedelta(days=1)).date().isoformat()
    mes = relogio().date().replace(day=1).isoformat()
    escolhas = {
        "paciente":[("consultar_vagas",{"inicio":dia,"fim":dia,"tipo_profissional":"dentista"}),
                    ("consultar_meus_agendamentos",{}),("consultar_lista_espera",{}),
                    ("consultar_ofertas_disponiveis",{}),("buscar_conhecimento",{"pergunta":"Quais documentos devo levar?"})],
        "gerente":[("consultar_indicadores",{"inicio":mes,"fim":relogio().date().isoformat()})],
        "profissional":[("consultar_agenda_profissional",{"dia":dia})]}
    def eventos():
        from app import db
        con = db.conectar()
        try:
            return [json.loads(r[0]) for r in con.execute("SELECT detalhe FROM auditoria WHERE acao='MCP_LOCAL' ORDER BY id")]
        finally:
            con.close()
    antes, detalhes, conexoes, encerramentos = foto(),[],0,0
    eventos_antes = len(eventos())
    protocolos, processos = set(),[]
    ferramentas = set()
    for login, chamadas in escolhas.items():
        with __import__("anyio").fail_after(25):
            async with Client(parametros_servidor(base,login),read_timeout_seconds=7,cache=None) as cliente:
                conexoes += 1
                protocolos.add(cliente.protocol_version)
                lista = await cliente.list_tools()
                disponiveis = {f.name:f for f in lista.tools}
                perfil = "paciente" if login.startswith("paciente") else login
                assert set(disponiveis) == {f.nome for f in REGISTRO.values() if perfil in f.perfis}
                pid = lista.meta["elosaude/processo"]
                processos.append({"pid":pid,"rss_bytes":psutil.Process(pid).memory_info().rss})
                for nome,args in chamadas:
                    esperado,duracao_direta = direto(base,login,nome,args)
                    inicio = time.perf_counter()
                    r = await cliente.call_tool(nome,args)
                    duracao = (time.perf_counter()-inicio)*1000
                    assert not r.is_error and r.structured_content == esperado
                    assert REGISTRO[nome].saida.model_validate(r.structured_content).model_dump() == esperado
                    assert json.loads(r.content[0].text) == esperado
                    ferramentas.add(nome)
                    detalhes.append({"ferramenta":nome,"codigo":"sucesso","equivalente":True,
                        "direto_ms":duracao_direta,"mcp_ms":duracao,"adicional_ms":duracao-duracao_direta})
        encerramentos += 1
        assert not psutil.pid_exists(pid), "Subprocesso não encerrado"
    async with Client(parametros_servidor(base,"paciente"),read_timeout_seconds=7,cache=None) as cliente:
        conexoes += 1
        protocolos.add(cliente.protocol_version)
        lista = await cliente.list_tools()
        pid = lista.meta["elosaude/processo"]
        for nome,args,esperado in [("consultar_indicadores",{"inicio":mes,"fim":dia},"sem-permissao"),
            ("cancelar_consulta",{},"escrita-bloqueada"),
            ("consultar_meus_agendamentos",{"paciente_id":999},"parametros-invalidos"),
            ("inexistente",{},"ferramenta-inexistente")]:
            inicio = time.perf_counter()
            r = await cliente.call_tool(nome,args)
            assert r.is_error
            codigo = json.loads(r.content[0].text)["codigo"]
            assert codigo == esperado
            detalhes.append({"ferramenta":nome if nome in REGISTRO else "nao-registrada",
                "codigo":codigo,"mcp_ms":(time.perf_counter()-inicio)*1000})
    encerramentos += 1
    assert not psutil.pid_exists(pid) and foto() == antes
    auditados = eventos()[eventos_antes:]
    assert sum(e["etapa"] == "conexao" for e in auditados) == conexoes
    assert sum(e["etapa"] == "encerramento" for e in auditados) == encerramentos
    assert sum(e["etapa"] == "chamada" for e in auditados) == len(detalhes)
    assert len(protocolos) == 1
    tempos = [d["mcp_ms"] for d in detalhes]
    resumo = ResumoAvaliacao(origem="avaliacao-local-sintetica",data=relogio().isoformat(),
        sdk=importlib.metadata.version("mcp"),protocolo=next(iter(protocolos)),conexoes=conexoes,
        encerramentos=encerramentos,chamadas=len(detalhes),autorizadas=7,bloqueadas=4,falhas=0,
        erros_validacao=1,equivalencias=7,ferramentas=sorted(ferramentas),
        media_ms=statistics.mean(tempos),p95_ms=sorted(tempos)[math.ceil(.95*len(tempos))-1],integracao_conforme=True)
    return {"resumo":resumo.model_dump(),"detalhes":detalhes,"processos":processos,
            "persistencia_administrativa_inalterada":True,"fixture":"SQLite temporário sintético",
            "independente":False,"sem_inferencia":True,"latencia_exclui_inicializacao":True}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--saida",type=Path,default=Path("resultados/mcp-demonstracao.json"))
    args = p.parse_args()
    try:
        with base_sintetica() as base:
            resultado = asyncio.run(demonstrar(base))
        args.saida.parent.mkdir(parents=True,exist_ok=True)
        args.saida.write_text(json.dumps(resultado,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(resultado["resumo"],ensure_ascii=False))
    except Exception:
        print("Demonstração MCP falhou; confira dependência opcional e configuração sintética.",file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
