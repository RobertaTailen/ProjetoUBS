"""Acrescenta verificações MCP ao roteiro de portais e agentes da Fase 05."""
from pathlib import Path


def acrescentar_mcp(codigo):
    # Aguarda a resposta real: o clique anterior dormia 1 s e lia toast vazio.
    ancora = '    ok("recepcao", "cadastrar paciente", "cadastrado" in toast(), toast())'
    novo = '''    ok("recepcao", "cadastrar paciente", espera("document.getElementById('toast').textContent==='Paciente cadastrado.' && document.getElementById('nNome').value===''") , toast())'''
    assert codigo.count(ancora) == 1
    codigo = codigo.replace(ancora, novo)
    ancora = '    ok("router", "estado explicito", ("habilitada" if ROUTER else "desligada") in texto("routerEstado"))'
    novo = '''
    ok("mcp", "inicialização separada e padrão desligado", "inicialização separada, padrão desligado" in texto("mcpEstado"))
    ok("mcp", "SDK efetivamente instalado", "SDK: 2.3.0" in texto("mcpEstado"))
    ok("mcp", "avaliação sintética separada do tráfego", "Avaliação local sintética" in texto("mcpAvaliacao") and "2026-07-28" in texto("mcpAvaliacao"))
    ok("mcp", "contagens medidas e equivalência", "4 / 4" in texto("mcpAvaliacao") and "11 / 7 / 4" in texto("mcpAvaliacao") and "7; cenários conformes" in texto("mcpAvaliacao"))
    ok("mcp", "limites e modelo explicitados", "não monitora servidores ativos" in texto("mcpAvaliacao") and "gerações: 0" in texto("mcpAvaliacao") and "Gate C pendente" in texto("mcpAvaliacao"))
    ok("mcp", "tabela acessível com amostra e rótulos", js("document.querySelectorAll('#mcpAvaliacao th[scope=col]').length===5 && document.querySelectorAll('#mcpAvaliacao td[data-rotulo]').length===5") and "N=11" in texto("mcpAvaliacao"))
    js("document.getElementById('mcpEstado').scrollIntoView()")
    foto("22-mcp-desktop")
'''
    assert codigo.count(ancora) == 1
    codigo = codigo.replace(ancora, ancora+novo)
    ancora = '    ws.close()'
    novo = '''
    entrar("paciente")
    ok("mcp", "portal do paciente sem seção gerencial MCP", js("document.getElementById('mcpEstado')===null"))
    entrar("gerente")
    clicar("#abas button[data-aba=inteligencia]")
    js("document.getElementById('mcpEstado').scrollIntoView()")
    ok("mcp", "painel MCP acessível em 375px", "11 / 7 / 4" in texto("mcpAvaliacao"))
    ok("mcp", "tabela MCP sem rolagem horizontal em 375px", js("document.documentElement.scrollWidth<=innerWidth"))
    foto("23-mcp-mobile")
'''
    assert codigo.count(ancora) == 1
    return codigo.replace(ancora, novo+ancora).replace("elosaude-fase05-edge-", "elosaude-fase06-edge-")


anterior = Path(__file__).resolve().parents[3]/"fase-05/evidencias/scripts/ui.py"
codigo = anterior.read_text(encoding="utf-8")
codigo = codigo.replace('exec(compile(codigo, str(__file__), "exec"))',
    'codigo = acrescentar_mcp(codigo)\nexec(compile(codigo, str(__file__), "exec"))')
exec(compile(codigo, str(__file__), "exec"))
