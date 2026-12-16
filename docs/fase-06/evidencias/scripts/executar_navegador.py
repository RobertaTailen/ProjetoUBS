"""Reutiliza o ensaio descartável anterior, com MCP separado e agentes opcionais."""
from pathlib import Path

anterior = Path(__file__).resolve().parents[3]/"fase-05/evidencias/scripts/executar_navegador.py"
codigo = anterior.read_text(encoding="utf-8")
codigo = codigo.replace('exec(compile(codigo, str(__file__), "exec"))', '''
codigo = codigo.replace("elosaude-fase05-ui-", "elosaude-fase06-ui-")
codigo = codigo.replace('"PYTHONUTF8": "1"}', '"AGENDAUBS_MCP_ENABLED": "0", "PYTHONUTF8": "1"}')
codigo = codigo.replace('oculto = getattr(', 'env.pop("AGENDAUBS_ISOLATED_ROOT", None)\\nenv.pop("AGENDAUBS_MCP_TOKEN", None)\\noculto = getattr(')
exec(compile(codigo, str(__file__), "exec"))
''')
exec(compile(codigo, str(__file__), "exec"))
