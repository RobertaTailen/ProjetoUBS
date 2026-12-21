"""Valida as jornadas dos cinco perfis no navegador (celular e desktop) sobre banco sintético descartável.

Saída: testes/jornadas.json (cada verificação com resultado) e capturas em depois/jornadas-*.png.
Uso: python docs/fase-07-ux/evidencias/scripts/validar_jornadas.py
"""
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nav import CELULAR, DESKTOP, Nav, Servidor  # noqa: E402

EVID = Path(__file__).resolve().parents[1]
CRU = re.compile(r"\b(AGENDADA|CONFIRMADA|COMPARECEU|FALTOU|CANCELADA)\b")
TECNICO = re.compile(r"\b(MCP|LLM|OpenAPI|AI Core|Gate [ABC]|P95|prompt|agentes? especializados?)\b", re.I)


def toast(n, trecho, t=8):
    return n.espera(f"(()=>{{const e=document.getElementById('toast');return e&&getComputedStyle(e).display==='block'&&e.textContent.includes({json.dumps(trecho)})}})()", t)


def dialogo(n, ok=True, t=6):
    if not n.espera("document.querySelector('dialog#esConfirma[open]')", t):
        return False
    n.clicar(f"#esConfirma [data-r='{1 if ok else 0}']", .6)
    return True


def alvos_ok(n, dims, m):
    """Celular: todo alvo interativo >= 44 px. Desktop: botões >= 40 px (links em texto corrido são isentos)."""
    if dims is CELULAR:
        return m["alvosMenores44"] == 0, str(m["exemplosAlvosPequenos"])
    q = n.js("[...document.querySelectorAll('button,a.btn')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&r.height<40}).map(e=>e.textContent.trim().slice(0,20))")
    return not q, str(q)


def corpo(n):
    return n.js("document.body.innerText")


def paciente(n, dims, rot):
    n.tela(dims)
    n.entrar("paciente")
    n.espera("document.querySelector('#proximaCorpo .data')", 10)
    txt = corpo(n)
    n.ok(rot, "saudação com primeiro nome", n.texto("#ola") == "Olá, Maria!", n.texto("#ola"))
    n.ok(rot, "próxima consulta em destaque com dia da semana", bool(re.search(r"(segunda|terça|quarta|quinta|sexta|sábado|domingo)", n.texto("#proximaCorpo"), re.I)), n.texto("#proximaCorpo")[:60].replace("\n", " "))
    n.ok(rot, "sem códigos de status brutos", not CRU.search(txt))
    n.ok(rot, "sem termos técnicos de arquitetura", not TECNICO.search(txt))
    m = n.verificar_pagina("paciente")
    n.ok(rot, "sem rolagem horizontal", not m["rolagemHorizontal"], f"{m['largura']}/{m['janela']}")
    n.ok(rot, "alvos de toque adequados (celular >= 44 px; desktop >= 40 px)", *alvos_ok(n, dims, m))
    n.ok(rot, "nenhum texto < 12 px", m["textoMenor12"] == 0, str(m["textoMenor12"]))
    n.ok(rot, "campos com rótulo e botões com nome", not m["camposSemRotulo"] and m["botoesSemNome"] == 0, str(m["camposSemRotulo"]))
    n.foto(f"jornadas-paciente-inicio-{rot}")
    # confirmar presença
    n.clicar("[data-acao=confirmar]")
    n.ok(rot, "confirmar presença: aviso específico", toast(n, "Presença confirmada para"), n.texto("#toast"))
    n.espera("document.querySelector('#proximaCorpo .alerta')", 5)
    n.ok(rot, "cartão mostra presença confirmada", "Presença confirmada" in n.texto("#proximaCorpo"))
    time.sleep(6.5)
    n.ok(rot, "aviso desaparece sozinho", n.js("getComputedStyle(document.getElementById('toast')).display") == "none")
    # marcar nova consulta (próximos horários)
    n.clicar("#grupoTipo input[value=enfermeiro]")
    n.clicar("#btnProximos", 1.5)
    n.espera("document.querySelector('#vs .horarios .btn[data-acao=reservar]')", 10)
    qt = n.js("document.querySelectorAll('#vs .horarios .btn[data-acao=reservar]').length")
    n.ok(rot, "próximos horários listados por dia (sem escolher data)", qt > 0, f"{qt} horários")
    n.foto(f"jornadas-paciente-horarios-{rot}")
    antes = n.js("document.querySelectorAll('#cs .consulta').length")
    n.clicar("#vs .horarios .btn[data-acao=reservar]")
    n.ok(rot, "confirmação em diálogo com resumo", n.espera("document.querySelector('dialog#esConfirma[open]')") and "Enfermagem" in n.texto("#esConfirma"), n.texto("#esConfirma")[:80].replace("\n", " "))
    n.foto(f"jornadas-paciente-dialogo-{rot}", False)
    dialogo(n, True)
    n.ok(rot, "consulta marcada: aviso com data e hora", toast(n, "Consulta marcada para"), n.texto("#toast"))
    time.sleep(1)
    n.ok(rot, "lista atualizada com a nova consulta", n.js("document.querySelectorAll('#cs .consulta').length") > antes or "Enfermagem" in corpo(n))
    # remarcar a próxima consulta
    n.js("window.scrollTo(0,0)")
    n.clicar("[data-acao=remarcar]", 1.5)
    n.espera("document.querySelector('#vs .horarios .btn[data-acao=reservar]')", 10)
    n.ok(rot, "remarcar: título e tipo travado", n.texto("#titulo") == "Remarcar consulta" and n.js("document.getElementById('grupoTipo').disabled"))
    n.clicar("#vs .horarios .btn[data-acao=reservar]")
    n.ok(rot, "remarcar: diálogo explica de/para", n.espera("document.querySelector('dialog#esConfirma[open]')") and " para " in n.texto("#esConfirma"), n.texto("#esConfirma")[:100].replace("\n", " "))
    dialogo(n, True)
    n.ok(rot, "consulta remarcada: aviso", toast(n, "remarcada para"), n.texto("#toast"))
    time.sleep(.8)
    # cancelar: primeiro desiste, depois confirma
    n.js("window.scrollTo(0,0)")
    n.clicar("[data-acao=cancelar]")
    n.espera("document.querySelector('dialog#esConfirma[open]')")
    foco = n.js("document.activeElement.textContent")
    n.ok(rot, "cancelar: foco inicial em 'Não, manter' (ação segura)", foco.strip() == "Não, manter", foco)
    dialogo(n, False)
    n.ok(rot, "desistir mantém a consulta", n.js("!!document.querySelector('#proximaCorpo [data-acao=cancelar]')"))
    n.clicar("[data-acao=cancelar]")
    dialogo(n, True)
    n.ok(rot, "cancelar: aviso com data", toast(n, "cancelada"), n.texto("#toast"))
    # lista de espera
    n.js("document.getElementById('tipoEspera').value='dentista'")
    n.clicar("#btnLista")
    n.ok(rot, "lista de espera: aviso claro", toast(n, "lista de espera de odontologia"), n.texto("#toast"))
    n.ok(rot, "lista de espera: item exibido", "Aguardando uma vaga" in n.texto("#le"))
    # assistente
    n.js("document.getElementById('assistente').scrollIntoView()")
    n.clicar("#sugestoes [data-pergunta='Como remarcar minha consulta?']")
    n.ok(rot, "assistente responde por sugestão", n.espera("document.querySelectorAll('#chat .chat-message.assistant').length>=2 && !document.getElementById('enviar').disabled", 12) and "remarcar" in n.texto("#chat").lower())
    n.preencher("#pergunta", "quero mudar meu horário de segunda")
    n.js("document.getElementById('chat-form').requestSubmit()")
    n.ok(rot, "'mudar meu horário' é entendido como remarcação", n.espera("document.getElementById('chat').textContent.includes('escolha confirmar, cancelar ou remarcar')", 12))
    n.espera("!document.getElementById('enviar').disabled", 8)
    n.clicar("#sugestoes [data-pergunta='Quero falar com a recepção']")
    n.ok(rot, "pedido de atendente → orientação humana local", "recepção da UBS" in n.texto("#chat"))
    n.preencher("#pergunta", "xqzw kjhg")
    n.js("document.getElementById('chat-form').requestSubmit()")
    n.ok(rot, "pergunta não compreendida → orienta a procurar a recepção", n.espera("document.getElementById('chat').textContent.includes('Procure a recepção')", 12))
    n.foto(f"jornadas-paciente-assistente-{rot}")
    m = n.verificar_pagina("paciente-final")
    n.ok(rot, "sem rolagem horizontal após as ações", not m["rolagemHorizontal"])
    n.ok(rot, "alvos de toque adequados após as ações", *alvos_ok(n, dims, m))


def recepcao(n, dims, rot):
    n.tela(dims)
    n.entrar("recepcao")
    n.espera("document.querySelector('#consultas table, #consultas .estado-vazio')", 10)
    abas = n.js("[...document.querySelectorAll('#abas button')].filter(b=>b.style.display!=='none').map(b=>b.textContent.trim().replace(/\\s+\\d+$/,''))")
    n.ok(rot, "recepção vê só as suas abas", abas == ["Agenda do dia", "Tarefas", "Lista de espera", "Pacientes"], str(abas))
    n.ok(rot, "sem link técnico de API para a recepção", n.js("document.getElementById('linkApi').hidden"))
    txt = corpo(n)
    n.ok(rot, "sem códigos brutos de status", not CRU.search(txt))
    n.ok(rot, "resumo do dia presente", n.js("document.querySelectorAll('#resumoDia .kpi').length") == 4)
    # busca de paciente
    n.preencher("#vBusca", "Luana")
    n.ok(rot, "busca filtra a lista de pacientes", n.js("document.querySelectorAll('#vPaciente option').length") == 1 and "Luana" in n.js("document.getElementById('vPaciente').options[0].text"))
    n.preencher("#vBusca", "zzzz")
    n.ok(rot, "busca sem resultado mostra aviso", "Nenhum paciente encontrado" in n.js("document.getElementById('vPaciente').options[0].text"))
    n.preencher("#vBusca", "Roberto")
    # agendar
    amanha = n.js("ES.somaDias(ES.hojeISO(),1)")
    n.preencher("#vData", amanha)
    n.clicar("#recepcao .linha > .btn", 1.2)
    n.espera("document.querySelector('#vagas .btn')", 8)
    n.ok(rot, "vagas livres como botões de horário", n.js("document.querySelectorAll('#vagas .btn').length") > 0)
    n.clicar("#vagas .btn")
    n.ok(rot, "agendar: diálogo cita paciente, dia e hora", n.espera("document.querySelector('dialog#esConfirma[open]')") and "Roberto" in n.texto("#esConfirma"), n.texto("#esConfirma")[:90].replace("\n", " "))
    dialogo(n, True)
    n.ok(rot, "agendar: aviso com nome e horário", toast(n, "agendada para"), n.texto("#toast"))
    # presença / falta / cancelamento / remarcação
    n.preencher("#cData", amanha)
    n.clicar("#recepcao .linha .btn.sec:last-of-type")
    n.espera("document.querySelector('#consultas table')", 8)
    n.foto(f"jornadas-recepcao-agenda-{rot}")
    linhas = n.js("document.querySelectorAll('#consultas tr').length")
    n.ok(rot, "agenda do dia lista a consulta criada", "Roberto" in n.texto("#consultas"), f"{linhas} linhas")
    n.clicar_na_linha("Roberto", "Faltou")
    n.ok(rot, "registrar falta pede confirmação", n.espera("document.querySelector('dialog#esConfirma[open]')") and "falta" in n.texto("#esConfirma").lower())
    dialogo(n, False)
    n.clicar_na_linha("Roberto", "Cancelar")
    n.ok(rot, "cancelar pede confirmação com contexto", n.espera("document.querySelector('dialog#esConfirma[open]')") and "Roberto" in n.texto("#esConfirma"), n.texto("#esConfirma")[:100].replace("\n", " "))
    dialogo(n, True)
    n.ok(rot, "cancelar: aviso", toast(n, "cancelada") or toast(n, "Consulta cancelada"), n.texto("#toast"))
    n.clicar_na_linha("", "Remarcar")
    if n.espera("document.querySelector('dialog#dlgRemarca[open]')", 4):
        n.ok(rot, "remarcar abre diálogo com a consulta atual", "consulta atual" in n.texto("#rInfo"), n.texto("#rInfo"))
        n.espera("document.querySelector('#rVagas .btn')", 6)
        n.foto(f"jornadas-recepcao-remarcar-{rot}", False)
        n.clicar("#rVagas .btn")
        n.espera("document.querySelector('dialog#esConfirma[open]')")
        dialogo(n, True)
        n.ok(rot, "remarcar: aviso", toast(n, "remarcada para"), n.texto("#toast"))
    else:
        n.ok(rot, "remarcar abre diálogo com a consulta atual", False, "diálogo não abriu")
    # tarefas
    n.clicar("#abas button[data-aba=tarefas]", 1)
    n.espera("document.querySelector('#listaTarefas table')", 8)
    n.ok(rot, "tarefas listadas", n.js("document.querySelectorAll('#listaTarefas tr').length") > 1)
    n.foto(f"jornadas-recepcao-tarefas-{rot}")
    n.js("[...document.querySelectorAll('#listaTarefas .btn.sec')].find(b=>/Respondido|Não atendeu/.test(b.textContent)).click()")
    n.ok(rot, "concluir tarefa: aviso", toast(n, "Tarefa concluída"), n.texto("#toast"))
    # lista de espera
    n.clicar("#abas button[data-aba=espera]", .8)
    n.preencher("#lBusca", "Teresa")
    n.clicar("#espera .linha .btn")
    n.ok(rot, "lista de espera: inclusão confirmada", toast(n, "incluído na lista de espera"), n.texto("#toast"))
    n.foto(f"jornadas-recepcao-espera-{rot}")
    m = n.verificar_pagina("recepcao")
    n.ok(rot, "sem rolagem horizontal", not m["rolagemHorizontal"], f"{m['largura']}/{m['janela']}")
    n.ok(rot, "alvos de toque adequados (celular >= 44 px; desktop >= 40 px)", *alvos_ok(n, dims, m))
    n.ok(rot, "campos com rótulo", not m["camposSemRotulo"], str(m["camposSemRotulo"]))


def gerente(n, dims, rot):
    n.tela(dims)
    n.entrar("gerente")
    n.espera("document.querySelectorAll('#kpis .kpi').length>0", 10)
    n.ok(rot, "gestor inicia em Indicadores", n.js("document.querySelector('#abas button.ativo').dataset.aba") == "painel")
    n.ok(rot, "indicadores essenciais presentes", n.js("document.querySelectorAll('#kpis .kpi').length") == 8)
    t = n.texto("#kpis")
    n.ok(rot, "comparecimento, faltas, vagas reaproveitadas e lista de espera visíveis", all(x in t for x in ["Comparecimento", "Faltas", "reaproveitadas", "lista de espera"]))
    n.ok(rot, "jargão de arquitetura fora da tela principal", not TECNICO.search(n.texto("#painel")))
    n.ok(rot, "altura do painel razoável (< 2.200 px)", n.js("document.getElementById('painel').getBoundingClientRect().height") < 2200, str(n.js("Math.round(document.getElementById('painel').getBoundingClientRect().height)")))
    n.ok(rot, "link da API só para o gestor", n.js("!document.getElementById('linkApi').hidden"))
    n.foto(f"jornadas-gestor-indicadores-{rot}")
    n.clicar("#sugestoesGestor [data-q]:first-child", 1)
    n.ok(rot, "pergunta ao assistente do gestor responde", n.espera("document.getElementById('toolsResposta').textContent.length>10 && !document.getElementById('toolsEnviar').disabled", 20), n.texto("#toolsResposta")[:100].replace("\n", " "))
    n.clicar("#painel .periodos .btn:first-child", 1.2)
    n.ok(rot, "período rápido atualiza as datas", n.js("document.getElementById('pIni').value") == n.js("ES.somaDias(ES.hojeISO(),-7)"))
    n.clicar("#painel details.recolhe summary")
    n.ok(rot, "faltosos por região recolhidos e agrupados por paciente", n.js("document.querySelectorAll('#faltosos details').length") > 0 and n.js("document.querySelectorAll('#faltosos details[open]').length") == 0)
    n.clicar("#abas button[data-aba=inteligencia]", 2)
    n.ok(rot, "IA técnica é aba secundária explicada", "equipe técnica" in n.texto("#inteligencia") and n.js("document.querySelectorAll('#inteligencia details.recolhe').length") >= 3)
    n.foto(f"jornadas-gestor-ia-tecnico-{rot}")
    n.clicar("#abas button[data-aba=lembretes]", .5)
    n.clicar("#lembretes .btn", 1.5)
    n.foto(f"jornadas-gestor-lembretes-{rot}")
    m = n.verificar_pagina("gestor")
    n.ok(rot, "sem rolagem horizontal", not m["rolagemHorizontal"], f"{m['largura']}/{m['janela']}")


def acs(n, dims, rot):
    n.tela(dims)
    n.entrar("acs")
    n.espera("document.querySelector('#buscaFaltosos details')", 10)
    n.ok(rot, "ACS vê só busca ativa e sem menu desnecessário", n.js("document.getElementById('abas').hidden") and n.js("document.querySelector('#abas button.ativo').dataset.aba") == "busca")
    n.ok(rot, "faltas agrupadas por paciente e destacadas", n.js("document.querySelectorAll('#buscaFaltosos tr').length") > 1 and "acompanhar" in n.texto("#buscaFaltosos"))
    n.ok(rot, "telefone permanece parcialmente oculto", "*****" in n.texto("#buscaFaltosos"))
    n.ok(rot, "sem link de API nem abas de recepção/gestão", n.js("document.getElementById('linkApi').hidden") and n.js("document.getElementById('abas').hidden"))
    n.foto(f"jornadas-acs-busca-{rot}")
    m = n.verificar_pagina("acs")
    n.ok(rot, "sem rolagem horizontal", not m["rolagemHorizontal"], f"{m['largura']}/{m['janela']}")
    n.ok(rot, "alvos de toque adequados (celular >= 44 px; desktop >= 40 px)", *alvos_ok(n, dims, m))
    # isolamento: a API continua negando recursos de outros perfis
    r = n.js("(async()=>{const s=JSON.parse(sessionStorage.getItem('agendaubs'));const h={Authorization:'Bearer '+s.token};const o={};for(const p of ['/tarefas','/indicadores?inicio=2026-01-01&fim=2026-01-31','/pacientes?limit=5','/lista-espera']){o[p]=(await fetch('/api/v1'+p,{headers:h})).status}return o})()")
    n.ok(rot, "API nega ao ACS tarefas, indicadores, pacientes e fila", all(v == 403 for v in r.values()), str(r))


def profissional(n, dims, rot):
    n.tela(dims)
    n.entrar("profissional")
    n.espera("document.querySelector('#agenda .resumo, #agenda .estado-vazio')", 10)
    n.ok(rot, "saudação com título e nome", n.texto("#ola") == "Olá, Dra. Ana!", n.texto("#ola"))
    n.ok(rot, "sem códigos brutos de status", not CRU.search(corpo(n)))
    n.ok(rot, "resumo da agenda do dia", "atendimento(s) marcado(s)" in n.texto("#agenda") or "Nenhum atendimento" in n.texto("#agenda"), n.texto("#agenda")[:90].replace("\n", " "))
    n.clicar("#diaAmanha", 1)
    n.ok(rot, "atalho Amanhã muda o dia", n.js("document.getElementById('dia').value") == n.js("ES.somaDias(ES.hojeISO(),1)"))
    n.clicar("#diaProx", 1)
    n.ok(rot, "navegação Próximo avança um dia", n.js("document.getElementById('dia').value") == n.js("ES.somaDias(ES.hojeISO(),2)"))
    n.clicar("#diaHoje", 1)
    n.foto(f"jornadas-profissional-agenda-{rot}")
    n.ok(rot, "profissional não vê ações de escrita na agenda", n.js("document.querySelectorAll('#agenda button').length") == 0)
    r = n.js("(async()=>{const s=JSON.parse(sessionStorage.getItem('agendaubs'));const h={Authorization:'Bearer '+s.token,'Content-Type':'application/json'};return (await fetch('/api/v1/consultas/1/presenca',{method:'POST',headers:h,body:JSON.stringify({compareceu:true})})).status})()")
    n.ok(rot, "API nega registrar presença ao profissional", r == 403, str(r))
    n.clicar("#sugestoes [data-pergunta='Qual documento preciso levar?']")
    n.ok(rot, "assistente do profissional responde", n.espera("document.querySelectorAll('#chat .chat-message.assistant').length>=2 && !document.getElementById('enviar').disabled", 12))
    m = n.verificar_pagina("profissional")
    n.ok(rot, "sem rolagem horizontal", not m["rolagemHorizontal"])
    n.ok(rot, "alvos de toque adequados (celular >= 44 px; desktop >= 40 px)", *alvos_ok(n, dims, m))


def login_e_link(n, dims, rot, url):
    n.tela(dims)
    n.ir("/")
    n.js("sessionStorage.clear()")
    n.ir("/")
    n.preencher("#lUser", "paciente")
    n.preencher("#lSenha", "errada")
    n.clicar("#login button[type=submit]", 1)
    n.ok(rot, "senha errada: mensagem humana no formulário", "Usuário ou senha incorretos" in n.texto("#loginErro"), n.texto("#loginErro"))
    n.ok(rot, "login sem texto técnico de ambiente", "AGENDAUBS" not in corpo(n))
    n.js("document.getElementById('verSenha').click()")
    n.ok(rot, "mostrar senha alterna o campo", n.js("document.getElementById('lSenha').type") == "text")
    n.foto(f"jornadas-login-erro-{rot}", False)
    n.clicar("#login details summary")
    n.clicar("#login .rapido .btn:nth-child(2)", 2)  # Recepção
    n.ok(rot, "acesso de demonstração entra no perfil escolhido", n.espera("document.getElementById('quem').textContent.includes('Recepção')", 8))
    # link do lembrete (sem login)
    tok = httpx.post(url + "/api/v1/auth/login", json={"login": "recepcao", "senha": "recepcao123"}, trust_env=False).json()["token"]
    token = None
    for d in range(0, 10):
        dia = n.js(f"ES.somaDias(ES.hojeISO(),{d})")
        cs = httpx.get(url + f"/api/v1/consultas?data={dia}", headers={"Authorization": "Bearer " + tok}, trust_env=False).json()
        ativas = [c for c in cs if c["status"] == "AGENDADA"]
        if ativas:
            token = ativas[-1]["token"]
            break
    n.ir("/")
    n.js("sessionStorage.clear()")
    n.ir(f"/#confirmar/{token}")
    n.espera("document.querySelector('#telaPaciente .data-grande')", 8)
    n.ok(rot, "link do lembrete: dia por extenso e hora", bool(re.search(r"(segunda|terça|quarta|quinta|sexta)", n.texto("#telaPaciente"), re.I)) and "às" in n.texto("#telaPaciente"), n.texto("#telaPaciente")[:80].replace("\n", " "))
    n.ok(rot, "link do lembrete: sem status bruto", not CRU.search(n.texto("#telaPaciente")))
    n.foto(f"jornadas-link-lembrete-{rot}", False)
    n.clicar("#telaPaciente .btn.grande:not(.perigo)", .5)
    n.ok(rot, "link: confirmar presença", toast(n, "presença está confirmada"), n.texto("#toast"))
    n.espera("document.getElementById('telaPaciente').textContent.includes('Presença confirmada')", 5)
    n.clicar("#telaPaciente .btn.perigo")
    dialogo(n, True)
    n.ok(rot, "link: cancelar com confirmação", toast(n, "cancelada"), n.texto("#toast"))
    n.ok(rot, "link: tela passa a indicar cancelamento", n.espera("document.getElementById('telaPaciente').textContent.includes('Cancelada')", 5))
    n.ir("/#confirmar/token-inexistente")
    n.espera("document.getElementById('telaPaciente').textContent.length>5")
    n.ok(rot, "link inválido: mensagem clara", "Link inválido" in n.texto("#telaPaciente"))


def main():
    n = None
    resultados, problemas = [], []
    for dims, rot in ((CELULAR, "celular"), (DESKTOP, "desktop")):
        with Servidor() as srv:                      # banco sintético novo por dispositivo: jornadas independentes
            n = Nav(srv.url, EVID / "depois")
            try:
                for nome, fn in (("paciente", paciente), ("recepcao", recepcao), ("gerente", gerente), ("acs", acs), ("profissional", profissional)):
                    n.contexto = f"{nome}-{rot}"
                    try:
                        fn(n, dims, f"{nome}/{rot}")
                    except Exception as e:  # uma falha de script não pode esconder as demais verificações
                        n.ok(f"{nome}/{rot}", "execução do roteiro sem exceção", False, repr(e)[:200])
                n.contexto = f"login-{rot}"
                try:
                    login_e_link(n, dims, f"login/{rot}", srv.url)
                except Exception as e:
                    n.ok(f"login/{rot}", "execução do roteiro sem exceção", False, repr(e)[:200])
            finally:
                n.fechar()
        resultados += n.resultados; problemas += n.problemas
    n.resultados, n.problemas = resultados, problemas
    if True:
        falhas = [r for r in n.resultados if not r[2]]
        esperados_401 = [p for p in n.problemas if p[1] == "http-401" and "/auth/login" in p[2]]
        esperados_404 = [p for p in n.problemas if p[1] == "http-404" and "token-inexistente" in p[2]]
        outros = [p for p in n.problemas if p not in esperados_401 and p not in esperados_404 and not (p[1] == "http-403")]
        saida = {"gerado_em": datetime.now().isoformat(timespec="seconds"), "total": len(n.resultados), "aprovadas": len(n.resultados) - len(falhas),
                 "falhas": [f"{a} | {b}" for a, b, _ in falhas], "excecoes_js_e_erros_http_inesperados": outros,
                 "respostas_negadas_esperadas": len(n.problemas) - len(outros), "resultados": [list(r) for r in n.resultados]}
        (EVID / "testes" / "jornadas.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\n{saida['aprovadas']}/{saida['total']} verificações aprovadas; {len(outros)} problemas de console/rede inesperados.")
        for o in outros:
            print("PROBLEMA:", o)
        for f in saida["falhas"]:
            print("FALHA:", f)
        raise SystemExit(1 if falhas or outros else 0)


if __name__ == "__main__":
    main()
