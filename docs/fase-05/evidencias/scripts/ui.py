"""Amplia o roteiro Edge anterior sem reescrever as verificações de portais."""
from pathlib import Path

anterior = Path(__file__).resolve().parents[3]/"fase-04-otimizacao/evidencias/scripts/ui.py"
codigo = anterior.read_text(encoding="utf-8")
codigo = codigo.replace('ATIVO = SIMULADO or ROUTER',
    'AGENTES = os.environ.get("ELOSAUDE_AGENTS_UI") == "1"\nATIVO = SIMULADO or ROUTER or AGENTES')
codigo = codigo.replace('SUFIXO = "router" if ROUTER else "simulado" if SIMULADO else "desligado"',
    'SUFIXO = "agentes" if AGENTES else "router" if ROUTER else "simulado" if SIMULADO else "desligado"')
ancora = '    ok("router", "estado explicito", ("habilitada" if ROUTER else "desligada") in texto("routerEstado"))'
novo = '''
    ok("agentes", "registro fixo de três responsabilidades", espera("document.querySelectorAll('#agentesRegistro tr').length===4"))
    ok("agentes", "ativação experimental explícita", ("habilitada" if AGENTES else "desligada") in texto("agentesEstado"))
    ok("agentes", "gates e geração separados", "sem geração no aplicativo" in texto("agentesEstado") and "Gate C pendente" in texto("agentesEstado"))
    ok("agentes", "métricas por origem, sem inventar modelo", "Uso local efetivo" in texto("agentesMetricas") and "Avaliação com modelo real" in texto("agentesMetricas"))
    if AGENTES:
        valor("toolsPergunta", "Indicadores deste mês? Como funciona a lista de espera?")
        clicar("#toolsEnviar")
        ok("agentes", "colaboração gerencial e institucional", espera("!document.getElementById('toolsEnviar').disabled && document.getElementById('toolsResposta').textContent.includes('Taxa de faltas:') && document.getElementById('toolsResposta').textContent.includes('lista de espera')"))
        ok("agentes", "fluxo visual medido com duas etapas", espera("document.querySelectorAll('#agentesFluxo li').length===2"))
        ok("agentes", "fluxo técnico sem pergunta ou dados pessoais", "Indicadores deste mês" not in texto("agentesFluxo") and "gestao" in texto("agentesFluxo") and "conhecimento" in texto("agentesFluxo"))
        js("document.getElementById('agentesFluxo').scrollIntoView()")
        foto("19-orquestracao-gestao")
'''
assert codigo.count(ancora) == 1
codigo = codigo.replace(ancora, ancora+novo)
ancora = '    ws.close()'
novo = '''
    if AGENTES:
        entrar("paciente")
        valor("pergunta", "Quais consultas tenho? Quais documentos levar?")
        js("document.getElementById('chat-form').requestSubmit()")
        ok("agentes", "colaboração no mesmo assistente móvel", espera("!document.getElementById('enviar').disabled && document.querySelectorAll('#chat .chat-card').length>0 && document.querySelector('#chat .chat-message:last-child').textContent.includes('documentos')"))
        ultima = js("document.querySelector('#chat .chat-message:last-child').textContent")
        ok("agentes", "paciente recebe fontes sem nomes internos", "Fonte:" in ultima and "consultar_meus_agendamentos" not in ultima and "orquestrador" not in ultima)
        ok("agentes", "colaboração sem rolagem horizontal em 375px", js("document.documentElement.scrollWidth<=innerWidth"))
        foto("20-colaboracao-mobile")
        valor("pergunta", "Minhas consultas? Minhas ofertas?")
        js("document.getElementById('chat-form').requestSubmit()")
        ok("agentes", "repetição de domínio solicita esclarecimento", espera("!document.getElementById('enviar').disabled && document.querySelector('#chat .chat-message:last-child').textContent.includes('áreas distintas')"))
        entrar("gerente")
        clicar("#abas button[data-aba=inteligencia]")
        js("document.getElementById('agentesRegistro').scrollIntoView()")
        ok("agentes", "painel de agentes responsivo em 375px", js("document.documentElement.scrollWidth<=innerWidth && document.querySelectorAll('#agentesRegistro tr').length===4"))
        foto("21-agentes-mobile")
'''
assert codigo.count(ancora) == 1
codigo = codigo.replace(ancora, novo+ancora)
codigo = codigo.replace("elosaude-fase04-edge-", "elosaude-fase05-edge-")
exec(compile(codigo, str(__file__), "exec"))
