"""Reutiliza o servidor descartável anterior, com configuração explícita de agentes."""
from pathlib import Path

anterior = Path(__file__).resolve().parents[3]/"fase-04-otimizacao/evidencias/scripts/executar_navegador.py"
codigo = anterior.read_text(encoding="utf-8")
codigo = codigo.replace('router_mode = "--router" in sys.argv',
    'router_mode = "--router" in sys.argv\nagentes_mode = "--agentes" in sys.argv')
codigo = codigo.replace('"PYTHONUTF8": "1"}',
    '"AGENDAUBS_AI_AGENTS_ENABLED": "1" if agentes_mode else "0", "ELOSAUDE_AGENTS_UI": "1" if agentes_mode else "0", "PYTHONUTF8": "1"}')
codigo = codigo.replace("elosaude-fase04-ui-", "elosaude-fase05-ui-")
exec(compile(codigo, str(__file__), "exec"))
