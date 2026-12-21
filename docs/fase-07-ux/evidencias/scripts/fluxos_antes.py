"""Registra o comportamento atual (antes) de fluxos de ação: mensagens, persistência de avisos."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nav import DESKTOP, CELULAR, Nav, Servidor
EVID = Path(__file__).resolve().parents[1]
r = {}
with Servidor() as srv:
    n = Nav(srv.url, EVID / "antes")
    try:
        n.tela(CELULAR)
        n.ir("/"); n.js("sessionStorage.clear()"); n.ir("/")
        n.preencher("#lUser", "paciente"); n.preencher("#lSenha", "errada"); n.clicar("#login .btn", 1)
        r["login_senha_errada_toast"] = n.texto("#toast"); n.foto("login-erro-celular", False)
        n.entrar("paciente"); n.espera("document.querySelectorAll('#cs article').length>0", 8)
        r["paciente_saudacao"] = n.texto("#ola")
        n.clicar("#cs article button"); time.sleep(1.2)   # Confirmar
        r["paciente_confirmar_aviso"] = n.texto("#notice"); n.foto("paciente-confirmou-celular", False)
        time.sleep(7)
        r["aviso_ainda_visivel_apos_7s"] = n.js("getComputedStyle(document.getElementById('notice')).display")
        n.clicar("#cs article .danger"); time.sleep(1.2)
        r["paciente_cancelar_aviso"] = n.texto("#notice")
        r["confirmacoes_solicitadas"] = n.js("window.__confirms")
        n.clicar("#espera button"); time.sleep(1)
        r["paciente_lista_espera_aviso"] = n.texto("#notice")
        n.foto("paciente-lista-espera-celular", True)
        n.ir("/"); n.js("sessionStorage.clear()"); n.ir("/")
        r["problemas"] = n.problemas
    finally:
        n.fechar()
(EVID / "testes" / "fluxos-antes.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(r, ensure_ascii=False, indent=1))
