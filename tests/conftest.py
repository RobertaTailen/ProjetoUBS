"""A suíte roda como ambiente de teste: o modo de demonstração é ligado de forma explícita (AU-06)."""
import os

os.environ.setdefault("AGENDAUBS_DEMO", "1")
