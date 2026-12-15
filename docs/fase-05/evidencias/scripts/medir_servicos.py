"""Reutiliza a medição HTTP/SQLite anterior, com agentes e uma colaboração adicional."""
from pathlib import Path

anterior = Path(__file__).resolve().parents[3]/"fase-04-otimizacao/evidencias/scripts/medir_servicos.py"
codigo = anterior.read_text(encoding="utf-8")
codigo = codigo.replace('"AGENDAUBS_AI_ROUTER_ENABLED": "1"',
    '"AGENDAUBS_AI_ROUTER_ENABLED": "0", "AGENDAUBS_AI_AGENTS_ENABLED": "1"')
codigo = codigo.replace('("profissional", "Minha agenda profissional amanhã")]',
    '("profissional", "Minha agenda profissional amanhã"), ("paciente", "Minhas consultas? Quais documentos levar?")]')
codigo = codigo.replace('"perfil": perfil, "latencia_http_ms": duracao',
    '"perfil": perfil, "tipo": "colaboracao" if texto.count("?") > 1 else "simples", "latencia_http_ms": duracao')
codigo = codigo.replace('"metricas_router": painel["roteamento"]', '"metricas_agentes": painel["agentes"]')
codigo = codigo.replace('("metricas_router", "medicoes")', '("metricas_agentes", "medicoes")')
codigo = codigo.replace("elosaude-router-http-", "elosaude-agentes-http-")
exec(compile(codigo, str(__file__), "exec"))
