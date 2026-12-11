"""Autenticação e perfis de acesso (RNF-SEC-02).

- Senhas guardadas só como hash PBKDF2-SHA256 com sal (nunca em texto).
- Token assinado com HMAC-SHA256, validade de 8h (um turno de trabalho).
- Cada rota declara quais perfis podem usá-la: `Depends(exige("recepcao", "gerente"))`.

Em produção, isto daria lugar a um provedor OAuth2/OIDC (por exemplo, o login
da prefeitura); a interface `exige(...)` continuaria a mesma.
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from dataclasses import dataclass

from fastapi import Depends, Header

from .erros import ErroNegocio

PERFIS = ("recepcao", "gerente", "acs", "integracao", "paciente", "profissional")
VALIDADE_S = 8 * 3600
ITERACOES = 200_000

# Usuários de demonstração (criados só com AGENDAUBS_DEMO diferente de "0")
USUARIOS_DEMO = [
    ("recepcao", "Maria (recepção)", "recepcao", "recepcao123"),
    ("gerente", "Ana (gerente)", "gerente", "gerente123"),
    ("acs", "João (ACS)", "acs", "acs123"),
    ("integracao", "Integração e-SUS", "integracao", "integracao123"),
]


SEGREDOS_PUBLICADOS = {"dev-apenas-troque-em-producao", "troque-este-segredo"}   # já estiveram no código
TAMANHO_MINIMO_SEGREDO = 32
_SEGREDO_DA_DEMONSTRACAO = secrets.token_bytes(32)   # AU-05: aleatório a cada execução
# AU-06: contas cujas senhas são públicas (login + "123"); só valem na demonstração.
LOGINS_DE_DEMONSTRACAO = {"recepcao", "gerente", "acs", "integracao", "paciente", "paciente2", "profissional"}


MICROAREA_ACS_DEMO = "Bairro de Fátima"


def modo_demo() -> bool:
    """Demonstração, desenvolvimento e testes: só com AGENDAUBS_DEMO=1, nunca por omissão."""
    return os.environ.get("AGENDAUBS_DEMO", "0") == "1"


def credencial_publica_recusada(login: str, senha: str) -> bool:
    return not modo_demo() and login in LOGINS_DE_DEMONSTRACAO and senha == f"{login}123"


def _segredo() -> bytes:
    valor = os.environ.get("AGENDAUBS_SECRET")
    if valor in SEGREDOS_PUBLICADOS:
        valor = None
    if modo_demo():
        return valor.encode() if valor else _SEGREDO_DA_DEMONSTRACAO
    if not valor or len(valor) < TAMANHO_MINIMO_SEGREDO:
        raise RuntimeError(f"Defina AGENDAUBS_SECRET com pelo menos {TAMANHO_MINIMO_SEGREDO} caracteres "
                           "(ou AGENDAUBS_DEMO=1 para a demonstração local)")
    return valor.encode()


def hash_senha(senha: str, sal: str | None = None) -> tuple[str, str]:
    sal = sal or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(sal), ITERACOES)
    return h.hex(), sal


def confere_senha(senha: str, hash_hex: str, sal: str) -> bool:
    return hmac.compare_digest(hash_senha(senha, sal)[0], hash_hex)


def _b64(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode()


def _unb64(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def emitir_token(login: str, perfil: str, agora: float | None = None) -> tuple[str, int]:
    exp = int((agora or time.time()) + VALIDADE_S)
    corpo = _b64(json.dumps({"sub": login, "perfil": perfil, "exp": exp}).encode())
    assinatura = _b64(hmac.new(_segredo(), corpo.encode(), hashlib.sha256).digest())
    return f"{corpo}.{assinatura}", exp


def ler_token(token: str) -> dict | None:
    try:
        corpo, assinatura = token.split(".")
    except ValueError:
        return None
    esperada = _b64(hmac.new(_segredo(), corpo.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(esperada, assinatura):
        return None
    try:
        dados = json.loads(_unb64(corpo))
    except (ValueError, json.JSONDecodeError):
        return None
    if dados.get("exp", 0) < time.time() or dados.get("perfil") not in PERFIS:
        return None
    return dados


@dataclass
class Usuario:
    login: str
    perfil: str

    @property
    def ator(self) -> str:
        return f"{self.perfil}:{self.login}"


def criar_usuarios_demo(con) -> None:
    for login, nome, perfil, senha in USUARIOS_DEMO:
        h, sal = hash_senha(senha)
        con.execute("INSERT OR IGNORE INTO usuarios (login, nome, perfil, senha_hash, sal) VALUES (?,?,?,?,?)",
                    (login, nome, perfil, h, sal))
    # Base de demonstração carregada antes de existir o vínculo do ACS (AU-13): liga à microárea fictícia.
    con.execute("INSERT OR IGNORE INTO acs_microareas (login, microarea) SELECT 'acs', ? "
                "WHERE EXISTS (SELECT 1 FROM pacientes WHERE microarea = ?) "
                "AND NOT EXISTS (SELECT 1 FROM acs_microareas WHERE login = 'acs')",
                (MICROAREA_ACS_DEMO, MICROAREA_ACS_DEMO))


def usuario_atual(authorization: str | None = Header(None, description="Bearer <token> obtido em /auth/login")) -> Usuario:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise ErroNegocio(401, "nao-autenticado", "Não autenticado", "Faça login e envie o token no cabeçalho Authorization.")
    dados = ler_token(authorization.split(" ", 1)[1].strip())
    if dados is None:
        raise ErroNegocio(401, "token-invalido", "Token inválido ou expirado", "Faça login novamente.")
    return Usuario(dados["sub"], dados["perfil"])


def exige(*perfis: str):
    """Dependência que só deixa passar os perfis listados (403 para os demais)."""
    def _dep(usuario: Usuario = Depends(usuario_atual)) -> Usuario:
        if usuario.perfil not in perfis:
            raise ErroNegocio(403, "sem-permissao", "Sem permissão",
                              f"O perfil {usuario.perfil} não pode executar esta ação.")
        return usuario
    return _dep
