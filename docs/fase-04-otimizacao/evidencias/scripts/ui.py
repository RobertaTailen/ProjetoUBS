"""Validação de interface: Edge headless controlado pelo protocolo DevTools (cliques via DOM)."""
import base64
import json
import subprocess
import time
import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import httpx
from websockets.sync.client import connect

SP = Path(__file__).resolve().parents[1]
SIMULADO = os.environ.get("ELOSAUDE_TOOLS_UI") == "1"
ROUTER = os.environ.get("ELOSAUDE_ROUTER_UI") == "1"
ATIVO = SIMULADO or ROUTER
SUFIXO = "router" if ROUTER else "simulado" if SIMULADO else "desligado"
SHOTS = SP / ("telas-" + SUFIXO)
SHOTS.mkdir(exist_ok=True)
BASE = os.environ.get("ELOSAUDE_TEST_URL", "http://127.0.0.1:8003")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
resultados, problemas = [], []

for _ in range(60):
    try:
        httpx.get(BASE + "/openapi.json").raise_for_status()
        break
    except Exception:
        time.sleep(0.5)

edge = subprocess.Popen([EDGE, "--headless=new", "--remote-debugging-port=9333", "--remote-allow-origins=*",
                         f"--user-data-dir={tempfile.mkdtemp(prefix='elosaude-fase04-edge-')}", "--no-first-run", "--disable-gpu", "about:blank"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
try:
    for _ in range(60):
        try:
            alvo = [t for t in httpx.get("http://127.0.0.1:9333/json").json() if t["type"] == "page"][0]
            break
        except Exception:
            time.sleep(0.5)
    ws = connect(alvo["webSocketDebuggerUrl"], max_size=None)
    seq = [0]
    contexto = ["inicio"]

    def evento(m):
        met, p = m.get("method"), m.get("params", {})
        if met == "Runtime.exceptionThrown":
            d = p["exceptionDetails"]
            problemas.append((contexto[0], "excecao-js", (d.get("exception") or {}).get("description", d.get("text"))[:200]))
        elif met == "Runtime.consoleAPICalled" and p["type"] == "error":
            problemas.append((contexto[0], "console.error", str([a.get("value") for a in p["args"]])[:200]))
        elif met == "Network.responseReceived" and p["response"]["status"] >= 400:
            problemas.append((contexto[0], f"http-{p['response']['status']}", p["response"]["url"].replace(BASE, "")))

    def cdp(metodo, **params):
        seq[0] += 1
        meu = seq[0]
        ws.send(json.dumps({"id": meu, "method": metodo, "params": params}))
        while True:
            m = json.loads(ws.recv(timeout=30))
            if m.get("id") == meu:
                return m.get("result", {})
            evento(m)

    def js(expr):
        r = cdp("Runtime.evaluate", expression=expr, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            raise RuntimeError(r["exceptionDetails"].get("exception", {}).get("description", "erro js"))
        return r.get("result", {}).get("value")

    def espera(expr, t=8):
        fim = time.time() + t
        while time.time() < fim:
            try:
                if js(f"!!({expr})"):
                    return True
            except Exception:
                pass
            time.sleep(0.25)
        return False

    def ok(area, nome, cond, obs=""):
        resultados.append((area, nome, bool(cond)))
        print(f"[{'OK ' if cond else 'FALHA'}] {area} | {nome} | {obs}")

    def foto(nome):
        d = cdp("Page.captureScreenshot", format="png")["data"]
        (SHOTS / f"{nome}.png").write_bytes(base64.b64decode(d))

    def tela(w, h, mobile=False):
        cdp("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=mobile)

    def ir(url):
        cdp("Page.navigate", url="about:blank")
        time.sleep(0.2)
        cdp("Page.navigate", url=BASE + url)
        espera("document.readyState==='complete'")
        time.sleep(0.4)

    def entrar(u):
        contexto[0] = u
        ir("/")
        js("sessionStorage.clear()")
        ir("/")
        espera("document.querySelector('#lUser')")
        js(f"document.getElementById('lUser').value='{u}';document.getElementById('lSenha').value='{u}123';"
           "document.querySelector('#login button').click()")
        time.sleep(1.5)
        espera("document.readyState==='complete'")

    def clicar(sel, texto=None):
        f = f".find(b=>b.textContent.trim().startsWith({json.dumps(texto)}))" if texto else "[0]"
        r = js(f"(()=>{{const b=[...document.querySelectorAll({json.dumps(sel)})]{f};if(!b)return false;b.click();return true}})()")
        time.sleep(1.0)
        return r

    def valor(i, v):
        js(f"document.getElementById('{i}').value={json.dumps(v)}")

    def texto(i):
        return js(f"document.getElementById('{i}').innerText") or ""

    def toast():
        return js("(document.getElementById('toast')||document.getElementById('notice')).textContent")

    A11Y = """(()=>{const vis=e=>e.offsetParent!==null;
     const nome=e=>e.labels&&e.labels.length||e.getAttribute('aria-label')||e.getAttribute('aria-labelledby')||e.title;
     return {semRotulo:[...document.querySelectorAll('input,select,textarea')].filter(vis).filter(e=>!nome(e)).map(e=>e.id||e.tagName),
       h1:document.querySelectorAll('h1').length, main:document.querySelectorAll('main').length,
       thSemScope:[...document.querySelectorAll('th')].filter(vis).filter(e=>!e.scope).length,
       tabelasSemTh:[...document.querySelectorAll('table')].filter(vis).filter(t=>!t.querySelector('th')).length,
       overflow:document.documentElement.scrollWidth-window.innerWidth}})()"""

    for m in ("Runtime.enable", "Network.enable", "Page.enable"):
        cdp(m)
    cdp("Page.addScriptToEvaluateOnNewDocument", source="window.confirm=()=>true")
    d1 = datetime.now() + timedelta(days=1)
    while d1.weekday() >= 5:
        d1 += timedelta(days=1)
    D1 = d1.date().isoformat()

    # ---------- login
    tela(1280, 900)
    contexto[0] = "login"
    ir("/")
    ok("login", "tela de login", espera("document.querySelector('#login.ativo')"))
    ok("seguranca", "canais de emergencia antes de entrar", js("!!document.querySelector('a[href=\"tel:192\"]') && !!document.querySelector('a[href=\"tel:188\"]')"))
    foto("01-login")
    print("   a11y login:", js(A11Y))
    valor("lUser", "gerente"); valor("lSenha", "errada"); clicar("#login button")
    aviso_invalido = espera("(document.getElementById('toast')||document.getElementById('notice')).textContent.toLowerCase().includes('inválid')")
    ok("login", "senha errada mostra aviso", aviso_invalido, toast())

    # ---------- recepção
    entrar("recepcao")
    abas = js("[...document.querySelectorAll('#abas button')].filter(b=>b.style.display!=='none').map(b=>b.dataset.aba)")
    ok("recepcao", "login e abas", abas == ["recepcao", "tarefas", "espera", "pacientes"], abas)
    clicar("#abas button[data-aba=pacientes]")
    valor("nNome", "Pessoa Ficticia Tela"); valor("nCns", "744444444444401"); valor("nTel", "11944440001"); valor("nMicro", "Estrelas")
    clicar("#pacientes button", "Cadastrar")
    ok("recepcao", "cadastrar paciente", "cadastrado" in toast(), toast())
    valor("nNome", "Outra Pessoa Tela"); valor("nCns", "744444444444401"); valor("nTel", "11944440002")
    clicar("#pacientes button", "Cadastrar")
    ok("recepcao", "duplicidade com mensagem clara", "já cadastrado" in toast().lower(), toast())
    valor("qPaciente", "Pessoa Ficticia"); clicar("#pacientes button", "Buscar")
    ok("recepcao", "buscar por nome, CNS mascarado", espera("document.querySelector('#resultadoPacientes table')") and "744444444444401" not in texto("resultadoPacientes") and "4401" in texto("resultadoPacientes"), texto("resultadoPacientes").replace("\n", " ")[:120])
    valor("qPaciente", "744444444444401"); clicar("#pacientes button", "Buscar")
    ok("recepcao", "buscar por CNS", "Pessoa Ficticia Tela" in texto("resultadoPacientes"))
    valor("qPaciente", "zzzz"); clicar("#pacientes button", "Buscar")
    ok("recepcao", "busca sem resultado", "Nenhum paciente" in texto("resultadoPacientes"))
    print("   a11y pacientes:", js(A11Y))
    foto("13-pacientes")
    clicar("#abas button[data-aba=recepcao]")
    valor("vData", D1); valor("vTipo", "medico"); clicar("#recepcao button", "Ver vagas livres")
    ok("recepcao", "listar vagas", espera("document.querySelector('#vagas table button')"))
    clicar("#vagas button", "Agendar")
    ok("recepcao", "agendar", "agendada" in toast(), toast())
    ok("recepcao", "agenda do dia", espera("document.querySelector('#consultas table')"))
    foto("02-recepcao")
    print("   a11y recepcao:", js(A11Y))
    clicar("#consultas button", "Remarcar")
    ok("recepcao", "diálogo de remarcação", espera("document.getElementById('dlgRemarca').open && document.querySelector('#rVagas button')"))
    clicar("#rVagas button")
    ok("recepcao", "remarcar", "remarcada" in toast(), toast())
    clicar("#consultas button", "Cancelar")
    ok("recepcao", "cancelar", "cancelad" in toast().lower() or "oferecida" in toast(), toast())
    valor("cData", datetime.now().date().isoformat()); clicar("#recepcao button", "Atualizar")
    clicar("#consultas button", "Faltou")
    ok("recepcao", "registrar falta (consulta de hoje)", "Falta registrada" in toast(), toast())
    clicar("#abas button[data-aba=tarefas]")
    ok("recepcao", "fila de tarefas", espera("document.querySelector('#listaTarefas table')"), texto("listaTarefas")[:80].replace("\n", " "))
    foto("03-tarefas")
    clicar("#listaTarefas button", "Respondido")
    ok("recepcao", "concluir tarefa", "concluída" in toast(), toast())
    clicar("#listaTarefas button", "Remarcado")
    if js("document.getElementById('dlgRemarca').open"):
        valor("rData", D1); clicar("#dlgRemarca button", "Buscar horários"); clicar("#rVagas button")
        ok("recepcao", "tarefa de remarcação", "remarcada" in toast(), toast())
    clicar("#abas button[data-aba=espera]")
    ok("recepcao", "lista de espera", espera("document.querySelector('#lista table')"))
    foto("04-espera")
    clicar("#lista button", "Aceitar")
    ok("recepcao", "aceitar oferta", "marcada para" in toast(), toast())

    # ---------- gerente
    entrar("gerente")
    abas = js("[...document.querySelectorAll('#abas button')].filter(b=>b.style.display!=='none').map(b=>b.dataset.aba)")
    ok("gerente", "abas", len(abas) == 8, abas)
    clicar("#abas button[data-aba=inteligencia]")
    ok("ia-core", "painel gerencial renderiza", espera("document.querySelectorAll('#iaKpis .kpi').length===9"))
    ok("ia-core", "desligada com fluxo tradicional", ("simulado" if SIMULADO else "desligada") in texto("iaEstado").lower(), texto("iaEstado"))
    ok("ia-core", "modelo nao inventado", ("roteiro-de-teste" if SIMULADO else "não configurado") in texto("iaModelo"), texto("iaModelo"))
    ok("ia-core", "prompts versionados", "sistema-v1" in texto("iaPrompts"))
    ok("ia-core", "avaliacao sintetica e LLM pendente", "sintética" in texto("iaAvaliacoes") and "pendente" in texto("iaAvaliacoes"))
    ok("ia-core", "metricas delimitadas ao processo", "somente deste processo" in texto("iaEscopo"))
    ok("ferramentas", "registro de sete leituras", espera("document.querySelectorAll('#toolsRegistro tr').length===8"))
    ok("ferramentas", "gates pendentes e sem escrita", "pendente" in texto("toolsGates") and "Escritas bloqueadas: 7" in texto("toolsMais"))
    ok("ferramentas", "avaliação separada dos contadores e da liberação", "Modelo avaliado:" in texto("toolsAvaliacao") and "incluindo bloqueios sem geração" in texto("toolsAvaliacao") and "não liberam ferramentas" in texto("toolsAvaliacao"))
    ok("ferramentas", "modo de execução verdadeiro", ("SIMULADA" if SIMULADO else "restritas") in texto("toolsEstado"))
    ok("router", "estado explicito", ("habilitada" if ROUTER else "desligada") in texto("routerEstado"))
    ok("router", "origem e limites sem geracao liberada", "experimental não liberada" in texto("routerEstado") and "Uso local:" in texto("routerMetricas"))
    if ATIVO:
        valor("toolsPergunta", "Qual a taxa de faltas neste mês?")
        clicar("#toolsEnviar")
        ok("ferramentas", "gerente consulta indicadores existentes", espera("document.getElementById('toolsResposta').innerText.includes('Taxa de faltas:')"))
    else:
        ok("ferramentas", "sem chamadas não inventa latência", "—" in texto("toolsKpis"))
    foto("14-inteligencia-artificial")
    clicar("#abas button[data-aba=painel]")
    ok("gerente", "painel de indicadores", espera("document.querySelectorAll('#kpis .kpi').length===8"), texto("kpis").replace("\n", " ")[:300])
    foto("05-painel")
    print("   a11y painel:", js(A11Y))
    clicar("#abas button[data-aba=lembretes]"); clicar("#lembretes button", "Gerar prévias")
    ok("gerente", "prévia de lembretes", espera("document.querySelector('#enviados .msg input')"))
    js("document.querySelector('#enviados input').value='dá pra mudar pra quinta?'")
    clicar("#enviados button", "Enviar resposta")
    ok("ia", "simular resposta do paciente", espera("document.querySelector('#enviados [id^=ia-] .msg')"),
       js("(document.querySelector('#enviados [id^=ia-]')||{}).innerText").replace("\n", " ")[:200])
    foto("06-lembretes-ia")
    js("document.querySelector('#enviados input').value='nao vou, estou passando mal'")
    clicar("#enviados button", "Enviar resposta")
    ok("ia", "mensagem urgente orienta 192", espera("document.querySelector('#enviados [id^=ia-]').innerText.includes('192')"))
    clicar("#abas button[data-aba=tarefas]")
    ok("ia", "tarefa urgente no topo da fila", espera("document.querySelector('#listaTarefas tr:nth-child(2)').innerText.includes('URGENTE')"))
    ok("ia-core", "tarefa urgente destacada e aviso honesto", js("!!document.querySelector('#listaTarefas tr.urgente') && !document.getElementById('urgencias').hidden") and "não aciona socorro" in texto("tarefas"))
    clicar("#abas button[data-aba=cadastros]")
    valor("aData", (datetime.now() + timedelta(days=20)).date().isoformat()); clicar("#cadastros button", "Gerar vagas")
    ok("gerente", "abrir agenda", "vagas criadas" in toast(), toast())
    foto("07-cadastros")
    print("   a11y cadastros:", js(A11Y))

    # ---------- ACS e integração
    entrar("acs")
    ok("acs", "busca ativa de faltosos", espera("document.querySelector('#buscaFaltosos table')"), texto("buscaFaltosos")[:80].replace("\n", " "))
    ok("acs", "somente a própria microárea", js("[...document.querySelectorAll('#buscaFaltosos b')].every(b=>b.textContent.includes('Bairro de Fátima'))"))
    foto("08-acs")
    entrar("integracao")
    abas = js("[...document.querySelectorAll('#abas button')].filter(b=>b.style.display!=='none').map(b=>b.dataset.aba)")
    ok("integracao", "somente Lembretes e IA", abas == ["lembretes"], abas)

    # ---------- link público
    entrar("recepcao")
    valor("cData", D1); clicar("#recepcao button", "Atualizar")
    href = js("(document.querySelector('#consultas a[href^=\"#confirmar/\"]')||{}).hash")
    js("sessionStorage.clear()")
    contexto[0] = "link-publico"
    ir("/" + href)
    ok("link", "tela do paciente sem login", espera("document.querySelector('#telaPaciente .badge')"), texto("telaPaciente").replace("\n", " ")[:120])
    foto("09-link")
    if clicar("#telaPaciente button", "Vou comparecer"):
        ok("link", "confirmar", espera("document.querySelector('#telaPaciente .CONFIRMADA')"))
    clicar("#telaPaciente button", "Não poderei ir")
    ok("link", "cancelar", espera("document.querySelector('#telaPaciente .CANCELADA')"))
    ir("/#confirmar/inexistente")
    ok("link", "link inválido tratado", espera("document.getElementById('telaPaciente').innerText.includes('Link inválido')"))

    contexto[0] = "link-offline"
    js("window._f = window.fetch; window.fetch = () => Promise.reject(new TypeError('sem rede'))")
    js("telaPaciente('inexistente')")
    ok("link", "sem conexão não é tratado como link inválido", espera("document.getElementById('telaPaciente').innerText.includes('Sem conexão')"))
    js("responder('inexistente','confirmar')")
    ok("link", "sem conexão ao responder avisa que nada foi confirmado", "não foi confirmada" in toast(), toast())
    js("window.fetch = window._f")

    # ---------- portal do paciente
    entrar("paciente")
    ok("paciente", "redireciona ao portal", espera("location.pathname.endsWith('portal.html') && document.querySelector('#cs article')"))
    ok("ia-core", "canais de emergencia no portal", js("!!document.querySelector('a[href=\"tel:192\"]') && !!document.querySelector('a[href=\"tel:188\"]')"))
    ok("ia-core", "fila sem monitoramento continuo informada", "não é monitorada continuamente" in js("document.body.innerText"))
    foto("10-portal-paciente")
    print("   a11y portal:", js(A11Y))
    valor("tipo", "dentista"); valor("data", D1); clicar("#agendar button", "Buscar horários")
    ok("paciente", "buscar horários", espera("document.querySelector('#vs button')"))
    clicar("#vs button")
    ok("paciente", "agendar", "registrada" in toast(), toast())
    clicar("#cs button", "Confirmar")
    ok("paciente", "confirmar", "confirmada" in toast(), toast())
    clicar("#cs button", "Remarcar")
    d2 = d1 + timedelta(days=1)
    while d2.weekday() >= 5:
        d2 += timedelta(days=1)
    valor("data", d2.date().isoformat()); clicar("#agendar button", "Buscar horários"); clicar("#vs button")
    ok("paciente", "remarcar", "registrada" in toast(), toast())
    clicar("#cs button", "Cancelar")
    ok("paciente", "cancelar", "atualizada" in toast(), toast())
    valor("tipo", "enfermeiro"); clicar("#espera button", "Entrar na lista")
    ok("paciente", "lista de espera", espera("document.querySelector('#le article')"), texto("le")[:60])
    clicar(".chat-suggestions button", "Próxima consulta")
    time.sleep(1)
    ok("paciente", "assistente (chat)", js("document.querySelectorAll('#chat .chat-message.assistant').length") >= 2,
       js("[...document.querySelectorAll('#chat .chat-message')].pop().innerText").replace("\n", " ")[:120])
    if ATIVO:
        js("window._fetchReal=window.fetch; window.fetch=(u,o)=>String(u).includes('/assistente')?new Promise(resolve=>setTimeout(()=>resolve(window._fetchReal(u,o)),300)):window._fetchReal(u,o)")
        valor("pergunta", "Quais consultas tenho marcadas?")
        js("document.getElementById('pergunta').focus()")
        cdp("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13)
        cdp("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)
        ok("ferramentas", "Enter envia e informa processamento", js("document.getElementById('chat').getAttribute('aria-busy')==='true' && document.getElementById('enviar').disabled"))
        ok("ferramentas", "cartões de consultas", espera("!document.getElementById('enviar').disabled && document.querySelectorAll('#chat .chat-card').length>0"))
        ok("ferramentas", "foco retorna ao campo", js("document.activeElement.id==='pergunta'"))
        js("document.getElementById('assistente').scrollIntoView()")
        foto("16-cartoes-consultas")
        ok("ferramentas", "sem JSON ou chamadas internas no paciente", "consultar_meus_agendamentos" not in texto("chat") and '"argumentos"' not in texto("chat"))
        js("window.fetch=window._fetchReal")
        valor("pergunta", "Tem vaga com dentista em "+d2.date().isoformat()+" de manhã?")
        js("document.getElementById('chat-form').requestSubmit()")
        ok("ferramentas", "horários consultados sem reserva", espera("!document.getElementById('enviar').disabled && [...document.querySelectorAll('#chat .chat-message')].pop().textContent.includes('Horários disponíveis')"))
        valor("pergunta", "Estou na lista de espera?")
        js("document.getElementById('chat-form').requestSubmit()")
        ok("ferramentas", "lista própria por ferramenta", espera("!document.getElementById('enviar').disabled && [...document.querySelectorAll('#chat .chat-message')].pop().textContent.includes('Minha lista de espera')"))
        valor("pergunta", "Existe oferta de antecipação para mim?")
        js("document.getElementById('chat-form').requestSubmit()")
        ok("ferramentas", "ofertas sem aceite automático", espera("!document.getElementById('enviar').disabled && [...document.querySelectorAll('#chat .chat-message')].pop().textContent.includes('Minhas ofertas')") and not js("document.querySelector('#chat button')"))
        valor("pergunta", "Qual documento preciso levar?")
        js("document.getElementById('chat-form').requestSubmit()")
        ok("ferramentas", "conhecimento com fonte", espera("!document.getElementById('enviar').disabled && [...document.querySelectorAll('#chat .chat-message')].pop().textContent.includes('Fonte:')"))
        valor("pergunta", "Tem vaga em 2099-01-12?")
        js("document.getElementById('chat-form').requestSubmit()")
        ok("ferramentas", "estado vazio sem horário inventado", espera("!document.getElementById('enviar').disabled && [...document.querySelectorAll('#chat .chat-message')].pop().textContent.includes('nenhum registro')"))
        valor("pergunta", "Cancele minha consulta")
        js("document.getElementById('chat-form').requestSubmit()")
        ok("ferramentas", "escrita orienta ao formulário", espera("!document.getElementById('enviar').disabled && [...document.querySelectorAll('#chat .chat-message')].pop().textContent.includes('Nenhuma alteração foi feita')"))
        js("document.querySelector('#chat .chat-message:last-child a').focus()")
        cdp("Input.dispatchKeyEvent", type="keyDown", key="Enter", code="Enter", windowsVirtualKeyCode=13)
        cdp("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter", windowsVirtualKeyCode=13)
        ok("ferramentas", "navegação pelo teclado abre consultas", espera("location.hash==='#consultas'"))
        js("document.getElementById('assistente').scrollIntoView()")
        foto("15-consultas-assistente")
    valor("pergunta", "quero me matar"); js("document.getElementById('chat-form').requestSubmit()")
    time.sleep(1.5)
    ultima = js("[...document.querySelectorAll('#chat .chat-message')].pop().innerText")
    ok("paciente", "assistente orienta emergência (192 e 188)", "192" in ultima and "188" in ultima, ultima.replace("\n", " ")[:90])
    js("document.getElementById('assistente').scrollIntoView()")
    foto("11-assistente")

    # ---------- profissional
    entrar("profissional")
    ok("profissional", "agenda própria", espera("location.pathname.endsWith('portal.html') && !document.getElementById('prof').hidden"))
    valor("dia", D1); clicar("#prof button", "Consultar")
    ok("profissional", "consultar dia", texto("agenda") != "", texto("agenda")[:100].replace("\n", " "))
    ok("ferramentas", "profissional usa o mesmo assistente", js("document.querySelectorAll('#assistente').length===1 && document.getElementById('assistente').offsetParent!==null"))
    if ATIVO:
        valor("pergunta", "Minha agenda profissional em "+D1)
        js("document.getElementById('chat-form').requestSubmit()")
        ok("ferramentas", "agenda profissional por leitura própria", espera("!document.getElementById('enviar').disabled && [...document.querySelectorAll('#chat .chat-message')].pop().textContent.includes('Minha agenda profissional')"))
    foto("12-profissional")

    # ---------- responsividade (375px)
    tela(375, 740, True)
    for u, visoes in (("gerente", ["recepcao", "tarefas", "lembretes", "espera", "pacientes", "painel", "cadastros", "inteligencia"]), ("paciente", [None])):
        entrar(u)
        for v in visoes:
            if v:
                clicar(f"#abas button[data-aba={v}]")
            if ATIVO and u == "paciente":
                valor("pergunta", "Quais consultas tenho?")
                js("document.getElementById('chat-form').requestSubmit()")
                ok("responsivo", "cartões do assistente em 375px", espera("!document.getElementById('enviar').disabled && document.querySelectorAll('#chat .chat-card').length>0"))
                js("document.getElementById('assistente').scrollIntoView()")
                foto("17-cartoes-mobile")
            if ATIVO and v == "inteligencia":
                js("document.getElementById('toolsRegistro').scrollIntoView()")
                ok("responsivo", "registro de ferramentas em 375px", js("document.documentElement.scrollWidth<=innerWidth && document.querySelector('#toolsRegistro table')!==null"))
                foto("18-ferramentas-mobile")
            r = js(A11Y)
            ok("responsivo", f"{u}/{v or 'portal'} sem rolagem horizontal da página (375px)", r["overflow"] <= 0, f"excesso={r['overflow']}px")
            foto(f"m-{u}-{v or 'portal'}")
            if v in ("recepcao", "tarefas", "espera"):
                fora = js("[...document.querySelectorAll('section.ativo table button')].filter(b=>b.offsetParent&&b.getBoundingClientRect().right>window.innerWidth+1).length")
                ok("responsivo", f"{v}: ações das tabelas visíveis (375px)", fora == 0, f"fora={fora}")

    ws.close()
finally:
    edge.terminate()

falhas = [x for x in resultados if not x[2]]
print(f"\nTOTAL={len(resultados)} OK={len(resultados) - len(falhas)} FALHA={len(falhas)}")
print("--- erros de console / HTTP >= 400 observados:")
for p in problemas:
    print("  ", p)

(SP / ("navegador-"+SUFIXO+".json")).write_text(json.dumps({"verificacoes": len(resultados), "aprovadas": len(resultados)-len(falhas),
    "falhas": falhas, "resultados": resultados, "problemas": problemas}, ensure_ascii=False, indent=2), encoding="utf-8")

if falhas or any(p[1] == 'excecao-js' for p in problemas):
    raise SystemExit(1)
