"""IA do EloSaúde. Nenhum módulo deste pacote acessa o banco nem altera dados.

- classificador: sugere a intenção da resposta do paciente (modelo estatístico);
- guarda: regras determinísticas que autorizam, ou não, a ação sugerida;
- emergencia: reconhece risco à vida antes de qualquer ação administrativa;
- assistente: orientação administrativa do portal;
- provedor: ponto único de chamada a um modelo generativo local (desligado por padrão).

Quem executa ações é app.servicos, depois de consultar este pacote.
"""
from .classificador import (DADOS, INTENCOES, LIMIAR, VERSAO, carregar_exemplos, interpretar, modelo,
                            normalizar, novo_modelo)

__all__ = ["DADOS", "INTENCOES", "LIMIAR", "VERSAO", "carregar_exemplos", "interpretar", "modelo",
           "normalizar", "novo_modelo"]
