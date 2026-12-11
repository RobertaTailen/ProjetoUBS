"""Falhas com códigos fixos: mensagens do servidor não vão para logs ou pacientes."""


class FalhaProvedor(Exception):
    def __init__(self, codigo: str):
        self.codigo = codigo
        super().__init__(codigo)
