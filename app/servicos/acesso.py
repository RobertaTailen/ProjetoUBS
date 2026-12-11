"""Autenticação e vínculo do login com paciente ou profissional."""
import threading
from datetime import datetime, timedelta

from ..auth import confere_senha, credencial_publica_recusada, emitir_token, hash_senha
from ..comum import ErroNegocio, auditar, iso, log


MAX_FALHAS_LOGIN, JANELA_LOGIN_MIN = 5, 15       # AU-09 / RNF-SEC-04
_SENHA_INEXISTENTE = hash_senha("conta-inexistente")
# A trava de escrita do SQLite não é uma fila justa: com muitos logins juntos, alguns esperavam além do limite.
# Dentro do processo, as gravações de login (curtas) passam uma de cada vez.
_FILA_DE_LOGIN = threading.Lock()


def _exigir_tentativas_disponiveis(con, ator: str, agora: datetime):
    falhas = con.execute("SELECT COUNT(*) FROM auditoria WHERE acao = 'LOGIN_FALHOU' AND ator = ? AND quando > ?",
                         (ator, iso(agora - timedelta(minutes=JANELA_LOGIN_MIN)))).fetchall()[0][0]
    if falhas >= MAX_FALHAS_LOGIN:
        log.warning("Login bloqueado temporariamente por excesso de tentativas")
        raise ErroNegocio(429, "muitas-tentativas", "Muitas tentativas",
                          f"Aguarde {JANELA_LOGIN_MIN} minutos para tentar de novo.",
                          {"Retry-After": str(JANELA_LOGIN_MIN * 60)})


def autenticar(con, dados, agora) -> dict:
    falha = f"anonimo:{dados.login[:30]}"
    _exigir_tentativas_disponiveis(con, falha, agora)
    linhas = con.execute("SELECT * FROM usuarios WHERE login = ?", (dados.login,)).fetchall()
    u = linhas[0] if linhas else None
    # usuário inexistente também paga o custo do hash, para o tempo de resposta não revelar contas
    confere = confere_senha(dados.senha, u["senha_hash"], u["sal"]) if u else \
        confere_senha(dados.senha, *_SENHA_INEXISTENTE) and False
    with _FILA_DE_LOGIN:
        con.execute("BEGIN IMMEDIATE")
        _exigir_tentativas_disponiveis(con, falha, agora)       # reconfere: tentativas em paralelo
        if not confere or credencial_publica_recusada(dados.login, dados.senha):
            auditar(con, agora, falha, "LOGIN_FALHOU", "usuario", None)
            con.commit()  # a tentativa falha fica na auditoria mesmo com o erro abaixo
            raise ErroNegocio(401, "credenciais-invalidas", "Login ou senha inválidos",
                              "Confira os dados e tente de novo.")
        token, exp = emitir_token(u["login"], u["perfil"])
        auditar(con, agora, f"{u['perfil']}:{u['login']}", "LOGIN", "usuario", u["id"])
        con.commit()
    return {"token": token, "tipo": "Bearer", "expira_em": exp, "login": u["login"], "nome": u["nome"], "perfil": u["perfil"]}


def vinculo(con, login: str, campo: str) -> int:
    """`campo` é paciente_id ou profissional_id; o escopo vem do login, nunca do cliente."""
    row = con.execute("SELECT paciente_id, profissional_id FROM vinculos_usuario WHERE login=?", (login,)).fetchone()
    if not row or row[campo] is None:
        raise ErroNegocio(403, "sem-vinculo", "Acesso não vinculado", "Procure a recepção.")
    return row[campo]
