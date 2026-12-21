"""Percorre os cinco portais no navegador (desktop e celular), captura telas e mede achados objetivos.

Uso: python docs/fase-07-ux/evidencias/scripts/auditoria.py antes|depois
Saída: PNGs em evidencias/<destino>/ e achados-<destino>.json em evidencias/testes/.
Somente dados sintéticos, banco descartável, servidor em loopback.
"""
import json
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nav import CELULAR, DESKTOP, Nav, Servidor  # noqa: E402

DESTINO = sys.argv[1] if len(sys.argv) > 1 else "antes"
EVID = Path(__file__).resolve().parents[1]
achados = {}


def passo(n, rotulo, dims, nome_tela, completa=True):
    """Fotografa a tela atual e mede achados objetivos."""
    n.contexto = f"{rotulo}/{nome_tela}"
    time.sleep(.5)
    sufixo = "desktop" if dims is DESKTOP else "celular"
    n.foto(f"{rotulo}-{nome_tela}-{sufixo}", completa)
    achados[f"{rotulo}/{nome_tela}/{sufixo}"] = n.verificar_pagina(rotulo)


def abas(n, perfil, rotulo, lista, dims):
    n.entrar(perfil)
    for aba in lista:
        n.clicar(f"#abas button[data-aba={aba}]")
        n.espera("!document.getElementById('carregando') || document.getElementById('carregando').hidden", 6)
        passo(n, rotulo, dims, aba)


def jornada_admin(n, dims):
    n.tela(dims)
    # login (tela de entrada)
    n.ir("/")
    n.js("sessionStorage.clear()")
    n.ir("/")
    passo(n, "login", dims, "entrada")
    abas(n, "recepcao", "recepcao", ["recepcao", "tarefas", "espera", "pacientes"], dims)
    # ações da recepção: ver vagas livres, gerar lembretes
    n.clicar("#abas button[data-aba=recepcao]")
    n.clicar("#recepcao .linha .btn")  # Ver vagas livres
    passo(n, "recepcao", dims, "vagas-livres")
    n.entrar("gerente")
    for aba in ["recepcao", "tarefas", "lembretes", "espera", "pacientes", "painel", "cadastros", "inteligencia"]:
        n.clicar(f"#abas button[data-aba={aba}]")
        if aba == "lembretes":
            n.clicar("#lembretes .btn")
            time.sleep(1.2)
        if aba == "inteligencia":
            time.sleep(1.5)
        passo(n, "gerente", dims, aba)
    abas(n, "acs", "acs", ["busca"], dims)


def jornada_portal(n, dims, perfil):
    n.tela(dims)
    n.entrar(perfil)
    n.espera("document.getElementById('ola') && document.getElementById('ola').textContent.startsWith('Olá')", 8)
    time.sleep(1)
    passo(n, perfil, dims, "inicio")
    if perfil == "paciente":
        n.clicar("#btnProximos, #agendar button")  # buscar horários (nova e antiga interface)
        time.sleep(1)
        passo(n, perfil, dims, "buscar-horarios")
        n.clicar(".chat-suggestions button, #sugestoes button")  # primeira sugestão
        n.espera("document.querySelectorAll('#chat .chat-message').length>=3", 10)
        time.sleep(.8)
        passo(n, perfil, dims, "assistente")
        n.preencher("#pergunta", "quero mudar meu horário de segunda")
        n.js("document.getElementById('chat-form').requestSubmit()")
        n.espera("document.querySelectorAll('#chat .chat-message').length>=5", 10)
        time.sleep(.8)
        passo(n, perfil, dims, "assistente-pergunta-livre")


def jornada_confirmacao(n, dims, servidor_url):
    import httpx
    n.tela(dims)
    tok = httpx.post(servidor_url + "/api/v1/auth/login", json={"login": "recepcao", "senha": "recepcao123"}, trust_env=False).json()["token"]
    hoje = datetime.now().strftime("%Y-%m-%d")
    for delta in range(0, 10):
        dia = (datetime.now() + timedelta(days=delta)).strftime("%Y-%m-%d")
        cs = httpx.get(servidor_url + f"/api/v1/consultas?data={dia}", headers={"Authorization": "Bearer " + tok}, trust_env=False).json()
        ativas = [c for c in cs if c["status"] == "AGENDADA"]
        if ativas:
            n.ir(f"/#confirmar/{ativas[0]['token']}")
            time.sleep(1)
            passo(n, "paciente", dims, "link-lembrete")
            return
    print("sem consulta AGENDADA para fotografar o link do lembrete")


if __name__ == "__main__":
    with Servidor() as srv:
        n = Nav(srv.url, EVID / DESTINO)
        try:
            for dims in (DESKTOP, CELULAR):
                jornada_admin(n, dims)
                jornada_portal(n, dims, "paciente")
                jornada_portal(n, dims, "profissional")
                jornada_confirmacao(n, dims, srv.url)
        finally:
            n.fechar()
        (EVID / "testes").mkdir(exist_ok=True)
        saida = {"gerado_em": datetime.now().isoformat(timespec="seconds"), "destino": DESTINO,
                 "problemas_de_console_e_rede": n.problemas, "achados": achados}
        (EVID / "testes" / f"achados-{DESTINO}.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{len(achados)} telas medidas; {len(n.problemas)} eventos de console/rede.")
