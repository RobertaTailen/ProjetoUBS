"""Compatibilidade: o assistente fica em app/ia/assistente.py."""
from .ia.assistente import orientar, responder_historico

__all__ = ["orientar", "responder_historico"]
