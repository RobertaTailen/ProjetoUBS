"""Diagnóstico local de encerramento, sem imprimir credenciais ou resultados."""
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from scripts.mcp_demo_client import base_sintetica, ambiente

codigo = '''
import asyncio, sys, time
from app.mcp_local import server
original = server.executar
def dump():
    for task in asyncio.all_tasks():
        task.print_stack(file=sys.stderr)
        c = task.get_coro()
        while c is not None:
            print(type(c).__name__,getattr(c,'cr_code',None),file=sys.stderr)
            frame = getattr(c,'cr_frame',None)
            if frame and frame.f_code.co_filename.endswith('mcp_local'+__import__('os').sep+'server.py'):
                print('relogio',time.monotonic(),'prazos',
                    {k:frame.f_locals[k] for k in ('inicio','prazo','restante') if k in frame.f_locals},file=sys.stderr)
            c = getattr(c,'cr_await',None)
async def executar():
    asyncio.get_running_loop().call_later(13,dump)
    await original()
server.executar = executar
raise SystemExit(server.main())
'''
with base_sintetica() as base:
    env = {k:os.environ[k] for k in ("SYSTEMROOT","TEMP","PATH") if k in os.environ}
    env.update(ambiente(base,"paciente"))
    env["AGENDAUBS_MCP_SESSION_SECONDS"] = "10"
    inicio = time.monotonic()
    p = subprocess.Popen([sys.executable,"-X","utf8","-c",codigo],stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,
        creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    try:
        try:
            p.wait(timeout=17)
            print("Saiu com stdin aberto",p.returncode,time.monotonic()-inicio)
        except subprocess.TimeoutExpired:
            print("Ainda ativo; fechando somente pipe do cliente para recolher o processo.")
            p.stdin.close()
            p.stdin = None
        stdout,stderr = p.communicate(timeout=8)
        print("stdout bytes:",len(stdout),"retorno:",p.returncode)
        print(stderr.decode("utf-8",errors="replace"))
    finally:
        if p.poll() is None: p.kill(); p.wait(timeout=5)
