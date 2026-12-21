"""Biblioteca de automação de navegador da Fase 07-UX.

Edge headless controlado pelo protocolo DevTools (websocket-client/websockets, já instalados;
nenhuma dependência nova). O servidor sobe em loopback com banco SINTÉTICO descartável criado na
pasta temporária: nenhum banco do projeto é aberto.
"""
import base64
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
from websockets.sync.client import connect

RAIZ = Path(__file__).resolve().parents[4]
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
OCULTO = getattr(subprocess, "CREATE_NO_WINDOW", 0)

PERFIS = {  # contas fictícias da demonstração local (AGENDAUBS_DEMO=1)
    "gerente": ("gerente", "gerente123"), "recepcao": ("recepcao", "recepcao123"),
    "acs": ("acs", "acs123"), "paciente": ("paciente", "paciente123"),
    "profissional": ("profissional", "profissional123"),
}
DESKTOP = (1366, 800, False)
CELULAR = (375, 812, True)


def porta_livre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Servidor:
    """uvicorn em loopback sobre banco sintético temporário."""

    def __init__(self, extra_env=None):
        self.pasta = Path(tempfile.mkdtemp(prefix="elosaude-ux-"))
        self.banco = self.pasta / "sintetico.db"
        assert self.banco.resolve().is_relative_to(self.pasta.resolve())
        self.porta = porta_livre()
        self.url = f"http://127.0.0.1:{self.porta}"
        self.env = {**os.environ, "AGENDAUBS_DB": str(self.banco), "AGENDAUBS_DEMO": "1", "AGENDAUBS_AUTO_SEED": "1",
                    "AGENDAUBS_WORKER": "0", "AGENDAUBS_AI_ENABLED": "0", "AGENDAUBS_MCP_ENABLED": "0",
                    "PYTHONUTF8": "1", **(extra_env or {})}
        for k in ("AGENDAUBS_ISOLATED_ROOT", "AGENDAUBS_MCP_TOKEN"):
            self.env.pop(k, None)

    def __enter__(self):
        self.log = (self.pasta / "servidor.txt").open("w", encoding="utf-8")
        self.proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(self.porta)],
                                     cwd=RAIZ, env=self.env, stdout=self.log, stderr=self.log, creationflags=OCULTO)
        for _ in range(150):
            try:
                if httpx.get(self.url + "/openapi.json", timeout=1, trust_env=False).status_code == 200:
                    return self
            except httpx.HTTPError:
                pass
            time.sleep(.2)
        raise RuntimeError("Servidor não iniciou")

    def __exit__(self, *a):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=15)
        finally:
            self.log.close()


class Nav:
    def __init__(self, base, pasta_fotos):
        self.base = base
        self.fotos = Path(pasta_fotos)
        self.fotos.mkdir(parents=True, exist_ok=True)
        self.problemas = []      # (contexto, tipo, detalhe)
        self.resultados = []     # (area, nome, ok)
        self.contexto = "inicio"
        self.seq = 0
        porta = porta_livre()
        self.edge = subprocess.Popen([EDGE, "--headless=new", f"--remote-debugging-port={porta}", "--remote-allow-origins=*",
                                      f"--user-data-dir={tempfile.mkdtemp(prefix='elosaude-ux-edge-')}", "--no-first-run",
                                      "--disable-gpu", "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=OCULTO)
        alvo = None
        for _ in range(80):
            try:
                alvo = [t for t in httpx.get(f"http://127.0.0.1:{porta}/json", trust_env=False).json() if t["type"] == "page"][0]
                break
            except Exception:
                time.sleep(.4)
        if not alvo:
            raise RuntimeError("Edge não iniciou")
        self.ws = connect(alvo["webSocketDebuggerUrl"], max_size=None)
        for dom in ("Page", "Runtime", "Network"):
            self.cdp(f"{dom}.enable")
        # confirm()/alert() bloqueiam o protocolo em modo headless: aceitar sempre, registrando o texto
        self.cdp("Page.addScriptToEvaluateOnNewDocument", source="window.__confirms=[];window.confirm=t=>{window.__confirms.push(String(t));return true};window.alert=t=>{window.__confirms.push('alert:'+t)};")

    # ---- protocolo
    def _evento(self, m):
        met, p = m.get("method"), m.get("params", {})
        if met == "Runtime.exceptionThrown":
            d = p["exceptionDetails"]
            self.problemas.append((self.contexto, "excecao-js", (d.get("exception") or {}).get("description", d.get("text"))[:240]))
        elif met == "Runtime.consoleAPICalled" and p["type"] == "error":
            self.problemas.append((self.contexto, "console.error", str([a.get("value") for a in p["args"]])[:240]))
        elif met == "Network.responseReceived" and p["response"]["status"] >= 400:
            self.problemas.append((self.contexto, f"http-{p['response']['status']}", p["response"]["url"].replace(self.base, "")))

    def cdp(self, metodo, **params):
        self.seq += 1
        meu = self.seq
        self.ws.send(json.dumps({"id": meu, "method": metodo, "params": params}))
        while True:
            m = json.loads(self.ws.recv(timeout=40))
            if m.get("id") == meu:
                return m.get("result", {})
            self._evento(m)

    def js(self, expr):
        r = self.cdp("Runtime.evaluate", expression=expr, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            raise RuntimeError(r["exceptionDetails"].get("exception", {}).get("description", "erro js"))
        return r.get("result", {}).get("value")

    def espera(self, expr, t=8):
        fim = time.time() + t
        while time.time() < fim:
            try:
                if self.js(f"!!({expr})"):
                    return True
            except Exception:
                pass
            time.sleep(.2)
        return False

    # ---- ações
    def tela(self, dims):
        w, h, mobile = dims
        self.cdp("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=mobile)

    def ir(self, caminho="/"):
        self.cdp("Page.navigate", url="about:blank")
        time.sleep(.15)
        self.cdp("Page.navigate", url=self.base + caminho)
        self.espera("document.readyState==='complete'")
        time.sleep(.5)

    def clicar(self, seletor, espera=0.35):
        achou = self.js(f"(()=>{{const e=document.querySelector({json.dumps(seletor)});if(!e)return false;e.scrollIntoView({{block:'center'}});e.click();return true}})()")
        time.sleep(espera)
        return bool(achou)

    def clicar_na_linha(self, trecho_da_linha, texto_botao, espera=0.4):
        """Clica no botão/link com o texto dado dentro da primeira linha de tabela que contém `trecho_da_linha`."""
        achou = self.js(f"(()=>{{const l=[...document.querySelectorAll('tr')].find(r=>r.textContent.includes({json.dumps(trecho_da_linha)})&&[...r.querySelectorAll('button,a')].some(x=>x.textContent.trim()==={json.dumps(texto_botao)}));if(!l)return false;const b=[...l.querySelectorAll('button,a')].find(x=>x.textContent.trim()==={json.dumps(texto_botao)});b.scrollIntoView({{block:'center'}});b.click();return true}})()")
        time.sleep(espera)
        return bool(achou)

    def preencher(self, seletor, valor):
        return self.js(f"(()=>{{const e=document.querySelector({json.dumps(seletor)});if(!e)return false;e.value={json.dumps(valor)};e.dispatchEvent(new Event('input',{{bubbles:true}}));e.dispatchEvent(new Event('change',{{bubbles:true}}));return true}})()")

    def texto(self, seletor):
        return self.js(f"(document.querySelector({json.dumps(seletor)})||{{}}).innerText||''") or ""

    def foto(self, nome, completa=True):
        params = {"format": "png"}
        if completa:
            m = self.cdp("Page.getLayoutMetrics")
            c = m.get("cssContentSize") or m["contentSize"]
            params.update(captureBeyondViewport=True, clip={"x": 0, "y": 0, "width": c["width"], "height": min(c["height"], 6000), "scale": 1})
        d = self.cdp("Page.captureScreenshot", **params)["data"]
        (self.fotos / f"{nome.replace('/', '-')}.png").write_bytes(base64.b64decode(d))

    def ok(self, area, nome, cond, obs=""):
        self.resultados.append((area, nome, bool(cond)))
        print(f"[{'OK ' if cond else 'FALHA'}] {area} | {nome} | {obs}", flush=True)

    def entrar(self, perfil):
        usuario, senha = PERFIS[perfil]
        self.ir("/")
        self.js("sessionStorage.clear()")
        self.ir("/")
        self.espera("document.getElementById('lUser')")
        self.preencher("#lUser", usuario)
        self.preencher("#lSenha", senha)
        self.clicar("#login .btn")
        self.espera("document.getElementById('quem') && document.getElementById('quem').textContent.length>0 || location.pathname.includes('portal')", 10)
        time.sleep(.8)

    # ---- heurísticas objetivas de acessibilidade/responsividade (sobre o DOM atual)
    def verificar_pagina(self, rotulo):
        """Retorna dict com achados mensuráveis da tela visível."""
        return self.js("""(()=>{
          const vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'};
          const nome=e=>(e.getAttribute('aria-label')||e.innerText||e.textContent||e.value||e.title||e.getAttribute('alt')||'').trim();
          const botoes=[...document.querySelectorAll('button,a[href],[role=button]')].filter(vis);
          const pequenos=botoes.filter(b=>{const r=b.getBoundingClientRect();return r.height<44||r.width<44}).map(b=>nome(b).slice(0,30)||b.tagName);
          const semNomeL=botoes.filter(b=>!nome(b));const semNome=semNomeL.length;
          const campos=[...document.querySelectorAll('input,select,textarea')].filter(vis);
          const semRotulo=campos.filter(c=>!(c.labels&&c.labels.length)&&!c.getAttribute('aria-label')&&!c.getAttribute('aria-labelledby')).map(c=>c.id||c.name||c.type);
          const imgsSemAlt=[...document.images].filter(i=>vis(i)&&i.getAttribute('alt')===null).length;
          const fontes=[...document.querySelectorAll('body *')].filter(e=>vis(e)&&e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())).map(e=>parseFloat(getComputedStyle(e).fontSize));
          return {rolagemHorizontal:document.documentElement.scrollWidth>innerWidth+1, largura:document.documentElement.scrollWidth, janela:innerWidth,
                  alvosMenores44:pequenos.length, exemplosAlvosPequenos:pequenos.slice(0,6), botoesSemNome:semNome, semNomeExemplos:semNomeL.slice(0,4).map(b=>b.outerHTML.slice(0,90)), camposSemRotulo:semRotulo,
                  imagensSemAlt:imgsSemAlt, textoMenor12:fontes.filter(f=>f<12).length, textoMenor14:fontes.filter(f=>f<14).length, totalTextos:fontes.length,
                  h1:document.querySelectorAll('h1').length, titulo:document.title, lang:document.documentElement.lang}
        })()""")

    def fechar(self):
        try:
            self.ws.close()
        finally:
            self.edge.terminate()
